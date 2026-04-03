import os
import re
import json
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from config import Config
from database import DB, init_db, get_connection
from agents.orchestrator import Orchestrator
from tools.file_tools import FileTools
from tools.web_search import WebSearchTool
from tools.code_executor import CodeExecutor
from tools.downloader import Downloader
from tools.shell_tools import ShellTools
from memory.memory_manager import MemoryManager
from auth import init_auth_db, register_user, login_user, validate_token, get_all_users
from functools import wraps

app = Flask(__name__, static_folder='static')
app.config['SECRET_KEY'] = Config.SECRET_KEY
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Initialize
init_db()
init_auth_db()
orchestrator = Orchestrator()


# --- Auth Middleware ---
def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        user = validate_token(token)
        if not user:
            return jsonify({"error": "Unauthorized"}), 401
        request.current_user = user
        return f(*args, **kwargs)
    return decorated


def require_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        user = validate_token(token)
        if not user:
            return jsonify({"error": "Unauthorized"}), 401
        if user['role'] != 'superadmin':
            return jsonify({"error": "Admin access required"}), 403
        request.current_user = user
        return f(*args, **kwargs)
    return decorated


# --- Auth Routes ---
@app.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.json
    ip = request.remote_addr
    return jsonify(login_user(data.get('username', ''), data.get('password', ''), ip_address=ip))


@app.route('/api/auth/register', methods=['POST'])
def api_register():
    data = request.json
    return jsonify(register_user(data.get('username', ''), data.get('password', '')))


@app.route('/api/auth/users', methods=['GET'])
@require_admin
def api_users():
    return jsonify(get_all_users())


@app.route('/api/auth/registration', methods=['POST'])
@require_admin
def toggle_registration():
    data = request.json
    enabled = data.get('enabled', True)
    conn = get_connection()
    conn.execute("UPDATE settings SET value = ? WHERE key = 'registration_enabled'", ('true' if enabled else 'false',))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "registration_enabled": enabled})


# --- Serve Frontend ---
@app.route('/')
def index():
    return send_from_directory('static', 'index.html')


@app.route('/static/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)


# --- Smart Router (fast keyword routing, no extra LLM call) ---
def smart_route(message, history, search_results, user_id=None):
    msg = message.lower()
    context_parts = []
    if search_results:
        context_parts.append(f"Web Search Results:\n{search_results}")
    memories = DB.search_memory(message[:100], user_id=user_id)
    if memories:
        mem_text = "\n".join([f"- {m['key']}: {m['value']}" for m in memories[:5]])
        context_parts.append(f"Relevant Memories:\n{mem_text}")
    context = "\n\n".join(context_parts) if context_parts else None

    heavy_keywords = ["build me", "create a project", "scaffold", "full app",
                      "build a", "gumawa ng project", "build an app", "make me a"]
    if any(kw in msg for kw in heavy_keywords):
        return orchestrator.route(message, conversation_history=history, search_results=search_results)

    debug_keywords = ["fix", "bug", "error", "debug", "traceback", "exception", "not working", "ayusin"]
    build_keywords = ["build", "scaffold", "generate project", "create app", "gumawa"]
    search_keywords_agent = ["search", "research", "find info", "look up", "what is the latest"]
    system_keywords = ["install", "deploy", "configure", "run command", "shell", "terminal"]

    agent = None
    if any(kw in msg for kw in debug_keywords):
        agent = orchestrator.agents["debugger"]
    elif any(kw in msg for kw in build_keywords):
        agent = orchestrator.agents["builder"]
    elif any(kw in msg for kw in search_keywords_agent):
        agent = orchestrator.agents["researcher"]
    elif any(kw in msg for kw in system_keywords):
        agent = orchestrator.agents["system"]
    else:
        agent = orchestrator.agents["coder"]

    result = agent.think(message, context=context, conversation_history=history)
    result["tools_used"] = [agent.name]
    result["project_name"] = None
    result["task_summary"] = message[:100]
    return result


# --- Chat API ---
@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json
    message = data.get('message', '')
    conversation_id = data.get('conversation_id')

    if not message:
        return jsonify({"error": "No message provided"}), 400

    # Get current user for data isolation
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    current_user = validate_token(token)
    user_id = current_user['id'] if current_user else None

    # Create or get conversation
    if not conversation_id:
        conversation_id = DB.create_conversation(message[:50], user_id=user_id)

    # Save user message
    DB.add_message(conversation_id, "user", message)

    # Get conversation history
    conv = DB.get_conversation(conversation_id)
    history = conv["messages"] if conv else []

    # Check if search is needed
    search_results = None
    search_keywords = ["search", "find", "what is", "how to", "latest", "news",
                       "look up", "research", "google", "hanapin", "ano ang"]
    if any(kw in message.lower() for kw in search_keywords):
        search_data = WebSearchTool.search(message, max_results=5)
        if search_data["success"]:
            search_results = WebSearchTool.format_results(search_data)

    # Smart routing: skip orchestrator for simple prompts (1 LLM call instead of 2)
    result = smart_route(message, history, search_results, user_id=user_id)

    ai_response = result["content"]
    agent_used = result.get("agent", "orchestrator")
    tools_used = result.get("tools_used", [])
    project_name = result.get("project_name")

    # Handle project building
    project_id = None
    if project_name:
        project_id = handle_project_creation(project_name, ai_response, result.get("task_summary", ""), user_id=user_id)

    # Save AI response
    DB.add_message(conversation_id, "assistant", ai_response,
                   agent_used=agent_used, tools_used=tools_used,
                   tokens_used=result.get("tokens", 0))

    # Auto-remember
    MemoryManager.auto_remember(conversation_id, message, ai_response, user_id=user_id)

    # Update conversation title if first message
    if len(history) <= 1:
        DB.update_conversation_title(conversation_id, message[:80])

    return jsonify({
        "response": ai_response,
        "conversation_id": conversation_id,
        "agent_used": agent_used,
        "tools_used": tools_used,
        "tokens": result.get("tokens", 0),
        "project_id": project_id,
        "search_results": search_results
    })


def handle_project_creation(project_name, ai_response, description, user_id=None):
    project_dir = os.path.join(Config.PROJECTS_DIR, project_name)
    project_id = DB.create_project(project_name, description, project_dir, user_id=user_id)
    DB.update_project_status(project_id, "building")

    # Parse code blocks from AI response and create files
    file_pattern = r'```(\S+)\n(.*?)```'
    matches = re.findall(file_pattern, ai_response, re.DOTALL)

    for filename, content in matches:
        # Skip language-only labels
        if filename in ['bash', 'shell', 'cmd', 'json', 'sql', 'text', 'markdown',
                        'python', 'javascript', 'html', 'css', 'typescript', 'jsx', 'tsx']:
            continue

        if '.' in filename or '/' in filename:
            file_path = os.path.join(project_dir, filename)
            FileTools.write_file(file_path, content.strip())

            lang = filename.split('.')[-1] if '.' in filename else 'text'
            DB.add_project_file(project_id, filename, content.strip(), lang)

    DB.update_project_status(project_id, "complete")
    return project_id


# --- Conversations API ---
@app.route('/api/conversations', methods=['GET'])
def get_conversations():
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    user = validate_token(token)
    user_id = user['id'] if user else None
    return jsonify(DB.get_conversations(user_id=user_id))


@app.route('/api/conversations/<cid>', methods=['GET'])
def get_conversation(cid):
    conv = DB.get_conversation(cid)
    if not conv:
        return jsonify({"error": "Not found"}), 404
    return jsonify(conv)


@app.route('/api/conversations/<cid>', methods=['DELETE'])
def delete_conversation(cid):
    DB.delete_conversation(cid)
    return jsonify({"success": True})


# --- Projects API ---
@app.route('/api/projects', methods=['GET'])
def get_projects():
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    user = validate_token(token)
    user_id = user['id'] if user else None
    return jsonify(DB.get_projects(user_id=user_id))


@app.route('/api/projects/<pid>', methods=['GET'])
def get_project(pid):
    proj = DB.get_project(pid)
    if not proj:
        return jsonify({"error": "Not found"}), 404
    return jsonify(proj)


@app.route('/api/projects/<pid>/download', methods=['GET'])
def download_project(pid):
    proj = DB.get_project(pid)
    if not proj:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"files": proj.get("files", []), "name": proj["name"]})


# --- Search API ---
@app.route('/api/search', methods=['POST'])
def search():
    data = request.json
    query = data.get('query', '')
    if not query:
        return jsonify({"error": "No query provided"}), 400
    results = WebSearchTool.search(query, max_results=data.get('max_results', 5))
    return jsonify(results)


# --- Execute API ---
@app.route('/api/execute', methods=['POST'])
def execute():
    data = request.json
    code = data.get('code', '')
    language = data.get('language', 'python')
    if not code:
        return jsonify({"error": "No code provided"}), 400
    result = CodeExecutor.execute(code, language)
    return jsonify(result)


# --- Download API ---
@app.route('/api/download', methods=['POST'])
def download():
    data = request.json
    url = data.get('url', '')
    if not url:
        return jsonify({"error": "No URL provided"}), 400
    result = Downloader.download_file(url, filename=data.get('filename'))
    return jsonify(result)


# --- Memory API ---
@app.route('/api/memory', methods=['GET'])
def get_memory():
    mem_type = request.args.get('type')
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    user = validate_token(token)
    user_id = user['id'] if user else None
    return jsonify(MemoryManager.recall_all(mem_type, user_id=user_id))


@app.route('/api/memory', methods=['POST'])
def save_memory():
    data = request.json
    result = MemoryManager.remember(
        data.get('key', ''),
        data.get('value', ''),
        data.get('type', 'fact'),
        data.get('importance', 0.5)
    )
    return jsonify(result)


# --- Agents API ---
@app.route('/api/agents', methods=['GET'])
def get_agents():
    return jsonify(orchestrator.get_agent_info())


@app.route('/api/agents/<name>/logs', methods=['GET'])
def get_agent_logs(name):
    limit = request.args.get('limit', 50, type=int)
    return jsonify(DB.get_agent_logs(name, limit))


# --- Shell API ---
@app.route('/api/shell', methods=['POST'])
def shell():
    data = request.json
    command = data.get('command', '')
    if not command:
        return jsonify({"error": "No command provided"}), 400
    result = ShellTools.run(command, timeout=data.get('timeout', 30))
    return jsonify(result)


# --- WebSocket for real-time chat ---
@socketio.on('message')
def handle_message(data):
    message = data.get('message', '')
    conversation_id = data.get('conversation_id')

    if not message:
        return

    if not conversation_id:
        conversation_id = DB.create_conversation(message[:50])

    DB.add_message(conversation_id, "user", message)
    emit('status', {'status': 'thinking', 'agent': 'orchestrator'})

    conv = DB.get_conversation(conversation_id)
    history = conv["messages"] if conv else []

    result = orchestrator.route(message, conversation_history=history)

    DB.add_message(conversation_id, "assistant", result["content"],
                   agent_used=result.get("agent"), tools_used=result.get("tools_used"))

    emit('response', {
        'response': result["content"],
        'conversation_id': conversation_id,
        'agent_used': result.get("agent"),
        'tools_used': result.get("tools_used", [])
    })


# --- File Upload API ---
@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400

    import uuid
    os.makedirs(Config.UPLOAD_DIR, exist_ok=True)

    ext = os.path.splitext(file.filename)[1]
    safe_name = f"{uuid.uuid4().hex}{ext}"
    save_path = os.path.join(Config.UPLOAD_DIR, safe_name)
    file.save(save_path)

    # Read file content for text files
    content = ""
    text_extensions = ['.py', '.js', '.html', '.css', '.json', '.txt', '.md', '.csv', '.xml', '.yaml', '.yml', '.sql', '.sh', '.bat', '.java', '.cpp', '.c', '.h', '.ts', '.tsx', '.jsx', '.php', '.rb', '.go', '.rs', '.swift', '.kt']

    if ext.lower() in text_extensions:
        try:
            with open(save_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except:
            content = "[Could not read file content]"
    elif ext.lower() in ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp']:
        content = f"[Image file: {file.filename} - {os.path.getsize(save_path)} bytes]"
    else:
        content = f"[Binary file: {file.filename} - {os.path.getsize(save_path)} bytes]"

    return jsonify({
        "success": True,
        "filename": file.filename,
        "saved_as": safe_name,
        "size": os.path.getsize(save_path),
        "content": content[:50000]
    })


if __name__ == '__main__':
    os.makedirs(Config.PROJECTS_DIR, exist_ok=True)
    os.makedirs(Config.UPLOAD_DIR, exist_ok=True)
    os.makedirs('data', exist_ok=True)
    print("\n" + "=" * 50)
    print("  AZURIEL AI - Guardian Intelligence Platform")
    print("  http://localhost:5000")
    print("=" * 50 + "\n")
    socketio.run(app, host='0.0.0.0', port=5000, debug=Config.DEBUG)
