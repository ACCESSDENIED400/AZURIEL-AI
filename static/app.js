// =============================================
//  AZURIEL AI - Frontend Application
// =============================================

const API = '';
let currentConversationId = null;
let currentUser = null;
let searchMode = false;

// --- Auth ---
function checkAuth() {
    const user = localStorage.getItem('azuriel_user');
    if (user) {
        currentUser = JSON.parse(user);
        showApp();
    } else {
        showLogin();
    }
}

function showLogin() {
    document.querySelector('.app').style.display = 'none';
    let overlay = document.querySelector('.auth-overlay');
    if (!overlay) {
        overlay = document.createElement('div');
        overlay.className = 'auth-overlay';
        overlay.innerHTML = `
            <div class="auth-box">
                <div class="logo-icon" style="width:64px;height:64px;font-size:24px;margin:0 auto 24px;background:linear-gradient(135deg,#4a7cff,#d4a853);border-radius:16px;display:flex;align-items:center;justify-content:center;color:white;font-weight:700">Az</div>
                <h2>Welcome to AZURIEL AI</h2>
                <p class="auth-subtitle">Sign in to your account</p>
                <div class="auth-error" id="auth-error"></div>
                <div id="auth-form">
                    <div class="form-group">
                        <label>Username</label>
                        <input type="text" class="form-input" id="auth-username" placeholder="Enter username" autocomplete="username">
                    </div>
                    <div class="form-group">
                        <label>Password</label>
                        <input type="password" class="form-input" id="auth-password" placeholder="Enter password" autocomplete="current-password">
                    </div>
                    <button class="auth-btn" onclick="handleLogin()">Sign In</button>
                    <div class="auth-toggle">
                        Don't have an account? <a onclick="showRegister()">Sign up</a>
                    </div>
                </div>
            </div>
        `;
        document.body.appendChild(overlay);

        // Enter key support
        overlay.querySelectorAll('.form-input').forEach(input => {
            input.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') handleLogin();
            });
        });
    }
    overlay.style.display = 'flex';
}

function showRegister() {
    const form = document.getElementById('auth-form');
    form.innerHTML = `
        <div class="form-group">
            <label>Username</label>
            <input type="text" class="form-input" id="auth-username" placeholder="Choose a username" autocomplete="username">
        </div>
        <div class="form-group">
            <label>Password</label>
            <input type="password" class="form-input" id="auth-password" placeholder="Choose a password" autocomplete="new-password">
        </div>
        <div class="form-group">
            <label>Confirm Password</label>
            <input type="password" class="form-input" id="auth-password2" placeholder="Confirm password" autocomplete="new-password">
        </div>
        <button class="auth-btn" onclick="handleRegister()">Create Account</button>
        <div class="auth-toggle">
            Already have an account? <a onclick="showLogin()">Sign in</a>
        </div>
    `;
    document.querySelector('.auth-box h2').textContent = 'Create Account';
    document.querySelector('.auth-subtitle').textContent = 'Sign up for AZURIEL AI';

    form.querySelectorAll('.form-input').forEach(input => {
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') handleRegister();
        });
    });
}

async function handleLogin() {
    const username = document.getElementById('auth-username').value.trim();
    const password = document.getElementById('auth-password').value;
    const errorEl = document.getElementById('auth-error');

    if (!username || !password) {
        errorEl.textContent = 'Please fill in all fields';
        errorEl.style.display = 'block';
        return;
    }

    try {
        const res = await fetch(`${API}/api/auth/login`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, password})
        });
        const data = await res.json();
        if (data.success) {
            currentUser = data.user;
            localStorage.setItem('azuriel_user', JSON.stringify(data.user));
            localStorage.setItem('azuriel_token', data.token);
            showApp();
        } else {
            errorEl.textContent = data.error || 'Login failed';
            errorEl.style.display = 'block';
        }
    } catch (err) {
        errorEl.textContent = 'Connection error. Please try again.';
        errorEl.style.display = 'block';
    }
}

async function handleRegister() {
    const username = document.getElementById('auth-username').value.trim();
    const password = document.getElementById('auth-password').value;
    const password2 = document.getElementById('auth-password2').value;
    const errorEl = document.getElementById('auth-error');

    if (!username || !password || !password2) {
        errorEl.textContent = 'Please fill in all fields';
        errorEl.style.display = 'block';
        return;
    }
    if (password !== password2) {
        errorEl.textContent = 'Passwords do not match';
        errorEl.style.display = 'block';
        return;
    }
    if (password.length < 6) {
        errorEl.textContent = 'Password must be at least 6 characters';
        errorEl.style.display = 'block';
        return;
    }

    try {
        const res = await fetch(`${API}/api/auth/register`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, password})
        });
        const data = await res.json();
        if (data.success) {
            currentUser = data.user;
            localStorage.setItem('azuriel_user', JSON.stringify(data.user));
            localStorage.setItem('azuriel_token', data.token);
            showApp();
        } else {
            errorEl.textContent = data.error || 'Registration failed';
            errorEl.style.display = 'block';
        }
    } catch (err) {
        errorEl.textContent = 'Connection error. Please try again.';
        errorEl.style.display = 'block';
    }
}

function showApp() {
    const overlay = document.querySelector('.auth-overlay');
    if (overlay) overlay.style.display = 'none';
    document.querySelector('.app').style.display = 'flex';

    // Update user info in sidebar
    updateUserInfo();
    loadConversations();
    loadProjects();
}

function updateUserInfo() {
    const footer = document.querySelector('.sidebar-footer');
    const initial = currentUser.username[0].toUpperCase();
    const role = currentUser.role === 'superadmin' ? 'Super Admin' : 'User';

    // Add user info before footer buttons
    let userDiv = document.querySelector('.user-info');
    if (!userDiv) {
        userDiv = document.createElement('div');
        userDiv.className = 'user-info';
        footer.parentNode.insertBefore(userDiv, footer);
    }
    userDiv.innerHTML = `
        <div class="user-avatar">${initial}</div>
        <div>
            <div class="user-name">${currentUser.username}</div>
            <div class="user-role">${role}</div>
        </div>
        <button class="logout-btn" onclick="logout()" title="Logout">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
        </button>
    `;

    // Show/hide admin features
    if (currentUser.role !== 'superadmin') {
        document.querySelectorAll('.admin-only').forEach(el => el.style.display = 'none');
    }
}

function logout() {
    localStorage.removeItem('azuriel_user');
    localStorage.removeItem('azuriel_token');
    currentUser = null;
    currentConversationId = null;
    location.reload();
}

function isAdmin() {
    return currentUser && currentUser.role === 'superadmin';
}

// --- Conversations ---
async function loadConversations() {
    try {
        const res = await fetch(`${API}/api/conversations`, {
            headers: {'Authorization': `Bearer ${localStorage.getItem('azuriel_token')}`}
        });
        const convs = await res.json();
        const list = document.getElementById('conversation-list');
        list.innerHTML = convs.map(c => `
            <div class="conv-item ${c.id === currentConversationId ? 'active' : ''}" onclick="loadConversation('${c.id}')">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                <span style="flex:1;overflow:hidden;text-overflow:ellipsis">${escapeHtml(c.title)}</span>
                <button class="btn-icon conv-delete" onclick="event.stopPropagation();deleteConversation('${c.id}')" style="width:24px;height:24px">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
            </div>
        `).join('');
    } catch (err) {
        console.error('Failed to load conversations:', err);
    }
}

async function loadConversation(id) {
    currentConversationId = id;
    try {
        const res = await fetch(`${API}/api/conversations/${id}`, {
            headers: {'Authorization': `Bearer ${localStorage.getItem('azuriel_token')}`}
        });
        const conv = await res.json();

        document.getElementById('topbar-title').textContent = conv.title;
        document.getElementById('welcome-screen').style.display = 'none';
        const messagesEl = document.getElementById('messages');
        messagesEl.innerHTML = '';

        conv.messages.forEach(msg => {
            appendMessage(msg.role, msg.content, msg.agent_used, msg.created_at);
        });

        loadConversations();
        scrollToBottom();
    } catch (err) {
        console.error('Failed to load conversation:', err);
    }
}

async function deleteConversation(id) {
    try {
        await fetch(`${API}/api/conversations/${id}`, {
            method: 'DELETE',
            headers: {'Authorization': `Bearer ${localStorage.getItem('azuriel_token')}`}
        });
        if (currentConversationId === id) {
            currentConversationId = null;
            createNewChat();
        }
        loadConversations();
    } catch (err) {
        console.error('Failed to delete conversation:', err);
    }
}

function createNewChat() {
    currentConversationId = null;
    document.getElementById('topbar-title').textContent = 'New Chat';
    document.getElementById('welcome-screen').style.display = 'flex';
    document.getElementById('messages').innerHTML = '';
    loadConversations();
}

// --- Projects ---
async function loadProjects() {
    try {
        const res = await fetch(`${API}/api/projects`, {
            headers: {'Authorization': `Bearer ${localStorage.getItem('azuriel_token')}`}
        });
        const projects = await res.json();
        const list = document.getElementById('project-list');
        list.innerHTML = projects.map(p => `
            <div class="proj-item" onclick="viewProject('${p.id}')">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>
                <span style="flex:1;overflow:hidden;text-overflow:ellipsis">${escapeHtml(p.name)}</span>
            </div>
        `).join('');
    } catch (err) {
        console.error('Failed to load projects:', err);
    }
}

async function viewProject(id) {
    try {
        const res = await fetch(`${API}/api/projects/${id}`, {
            headers: {'Authorization': `Bearer ${localStorage.getItem('azuriel_token')}`}
        });
        const proj = await res.json();
        showPanel('project', proj);
    } catch (err) {
        console.error('Failed to load project:', err);
    }
}

// --- Send Message ---
async function sendMessage() {
    const input = document.getElementById('message-input');
    const message = input.value.trim();
    if (!message) return;

    // Check admin-only features
    const adminOnlyKeywords = ['shell', 'execute', 'run command', 'download', 'install'];
    if (!isAdmin() && adminOnlyKeywords.some(kw => message.toLowerCase().includes(kw))) {
        // Allow but note it's limited
    }

    input.value = '';
    autoResize(input);

    // Hide welcome, show messages
    document.getElementById('welcome-screen').style.display = 'none';

    // Add user message
    appendMessage('user', message);
    scrollToBottom();

    // Show thinking
    setStatus('thinking', 'Thinking...');
    showThinking();

    let fullMessage = message;
    if (attachedFile && attachedFile.content) {
        fullMessage = `${message}\n\n--- Attached File: ${attachedFile.filename} ---\n${attachedFile.content}`;
        attachedFile = null;
    }

    try {
        const res = await fetch(`${API}/api/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('azuriel_token')}`
            },
            body: JSON.stringify({
                message: fullMessage,
                conversation_id: currentConversationId,
                search_mode: searchMode
            })
        });
        const data = await res.json();

        hideThinking();
        currentConversationId = data.conversation_id;

        appendMessage('assistant', data.response, data.agent_used);

        if (data.search_results) {
            document.getElementById('agent-indicator').textContent =
                `Web search performed | Agent: ${data.agent_used} | Tokens: ${data.tokens}`;
        } else {
            document.getElementById('agent-indicator').textContent =
                `Agent: ${data.agent_used} | Tokens: ${data.tokens}`;
        }

        setStatus('active', 'Ready');
        loadConversations();
        loadProjects();
        scrollToBottom();
    } catch (err) {
        hideThinking();
        appendMessage('assistant', `Connection error: ${err.message}. Make sure the server is running.`);
        setStatus('active', 'Ready');
        scrollToBottom();
    }
}

// --- Message Rendering ---
function appendMessage(role, content, agentUsed, timestamp) {
    const messagesEl = document.getElementById('messages');
    const div = document.createElement('div');
    div.className = `message ${role}`;

    const initial = role === 'user' ? (currentUser ? currentUser.username[0].toUpperCase() : 'U') : 'Az';
    const name = role === 'user' ? (currentUser ? currentUser.username : 'You') : 'AZURIEL AI';
    const time = timestamp ? new Date(timestamp).toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'}) : new Date().toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'});

    let agentBadge = '';
    if (agentUsed && role === 'assistant') {
        agentBadge = `<span class="message-agent">${agentUsed}</span>`;
    }

    const renderedContent = role === 'assistant' ? renderMarkdown(content) : escapeHtml(content);

    div.innerHTML = `
        <div class="message-avatar">${initial}</div>
        <div class="message-body">
            <div class="message-header">
                <span class="message-name">${name}</span>
                ${agentBadge}
                <span class="message-time">${time}</span>
            </div>
            <div class="message-content">${renderedContent}</div>
        </div>
    `;

    messagesEl.appendChild(div);

    // Highlight code blocks
    div.querySelectorAll('pre code').forEach(block => {
        hljs.highlightElement(block);
    });
}

function renderMarkdown(text) {
    // Configure marked
    marked.setOptions({
        breaks: true,
        gfm: true,
        highlight: function(code, lang) {
            if (lang && hljs.getLanguage(lang)) {
                return hljs.highlight(code, {language: lang}).value;
            }
            return hljs.highlightAuto(code).value;
        }
    });

    let html = marked.parse(text);

    // Add copy buttons to code blocks
    html = html.replace(/<pre><code class="language-(\w+)">/g, (match, lang) => {
        return `<div class="code-header"><span class="code-lang">${lang}</span><button class="code-copy" onclick="copyCode(this)">Copy</button></div><pre><code class="language-${lang}">`;
    });

    return html;
}

function copyCode(btn) {
    const pre = btn.closest('.code-header').nextElementSibling;
    const code = pre.querySelector('code').textContent;
    navigator.clipboard.writeText(code).then(() => {
        btn.textContent = 'Copied!';
        setTimeout(() => btn.textContent = 'Copy', 2000);
    });
}

// --- UI Helpers ---
function showThinking() {
    const messagesEl = document.getElementById('messages');
    const div = document.createElement('div');
    div.className = 'thinking';
    div.id = 'thinking-indicator';
    div.innerHTML = `
        <div class="message-avatar" style="background:linear-gradient(135deg,#4a7cff,#d4a853);color:white;width:32px;height:32px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:600">Az</div>
        <div class="thinking-dots"><span></span><span></span><span></span></div>
        <span>AZURIEL is thinking...</span>
    `;
    messagesEl.appendChild(div);
    scrollToBottom();
}

function hideThinking() {
    const el = document.getElementById('thinking-indicator');
    if (el) el.remove();
}

function setStatus(type, text) {
    const dot = document.querySelector('.status-dot');
    const statusText = document.querySelector('.topbar-status span:last-child');
    dot.className = `status-dot ${type}`;
    statusText.textContent = text;
}

function scrollToBottom() {
    const chatArea = document.getElementById('chat-area');
    setTimeout(() => chatArea.scrollTop = chatArea.scrollHeight, 50);
}

function autoResize(textarea) {
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 200) + 'px';
}

function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
}

function setPrompt(text) {
    document.getElementById('message-input').value = text;
    document.getElementById('message-input').focus();
    autoResize(document.getElementById('message-input'));
}

function toggleSearchMode() {
    searchMode = !searchMode;
    const btn = document.getElementById('search-btn');
    btn.classList.toggle('active', searchMode);
    document.getElementById('agent-indicator').textContent =
        searchMode ? 'Web search enabled - results will be included' : 'Orchestrator routes to the best agent automatically';
}

function toggleSidebar() {
    document.getElementById('sidebar').classList.toggle('open');
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// --- Panels ---
function showPanel(type, data) {
    const panel = document.getElementById('side-panel');
    const title = document.getElementById('panel-title');
    const content = document.getElementById('panel-content');
    panel.classList.add('open');

    if (type === 'agents') {
        title.textContent = 'Agents';
        loadAgentsPanel(content);
    } else if (type === 'memory') {
        title.textContent = 'Memory';
        loadMemoryPanel(content);
    } else if (type === 'project') {
        title.textContent = data.name;
        loadProjectPanel(content, data);
    }
}

function closePanel() {
    document.getElementById('side-panel').classList.remove('open');
}

async function loadAgentsPanel(container) {
    try {
        const res = await fetch(`${API}/api/agents`, {
            headers: {'Authorization': `Bearer ${localStorage.getItem('azuriel_token')}`}
        });
        const agents = await res.json();
        const icons = {coder: '&#9998;', builder: '&#9878;', researcher: '&#9883;', debugger: '&#9881;', system: '&#9874;'};
        const colors = {coder: '#4a7cff', builder: '#d4a853', researcher: '#60a5fa', debugger: '#fbbf24', system: '#34d399'};

        container.innerHTML = agents.map(a => `
            <div class="agent-card">
                <div class="agent-card-header">
                    <div class="agent-icon" style="background:${colors[a.name] || '#666'}">${icons[a.name] || '&#9733;'}</div>
                    <span class="agent-name">${a.name.charAt(0).toUpperCase() + a.name.slice(1)}</span>
                    <span class="agent-status">${a.status}</span>
                    ${!isAdmin() && a.name === 'system' ? '<span class="restricted-badge">Admin Only</span>' : ''}
                </div>
                <div class="agent-desc">${a.description}</div>
            </div>
        `).join('');
    } catch (err) {
        container.innerHTML = '<p style="color:var(--text-secondary)">Failed to load agents</p>';
    }
}

async function loadMemoryPanel(container) {
    try {
        const res = await fetch(`${API}/api/memory`, {
            headers: {'Authorization': `Bearer ${localStorage.getItem('azuriel_token')}`}
        });
        const memories = await res.json();
        if (memories.length === 0) {
            container.innerHTML = '<p style="color:var(--text-secondary);text-align:center;padding:40px 0">No memories yet. Chat with AZURIEL to build memories.</p>';
            return;
        }
        container.innerHTML = memories.map(m => `
            <div class="memory-item">
                <div class="memory-type">${m.type}</div>
                <div class="memory-key">${escapeHtml(m.key)}</div>
                <div class="memory-value">${escapeHtml(m.value)}</div>
            </div>
        `).join('');
    } catch (err) {
        container.innerHTML = '<p style="color:var(--text-secondary)">Failed to load memories</p>';
    }
}

function loadProjectPanel(container, project) {
    const files = project.files || [];
    container.innerHTML = `
        <div style="margin-bottom:16px">
            <div style="font-size:12px;color:var(--text-secondary);margin-bottom:4px">Status</div>
            <div style="font-size:14px;font-weight:500">${project.status}</div>
        </div>
        <div style="margin-bottom:16px">
            <div style="font-size:12px;color:var(--text-secondary);margin-bottom:4px">Tech Stack</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap">
                ${(project.tech_stack || []).map(t => `<span style="font-size:11px;padding:2px 8px;background:var(--bg-active);border-radius:10px;color:var(--gold)">${t}</span>`).join('')}
            </div>
        </div>
        <div style="font-size:12px;color:var(--text-secondary);margin-bottom:8px">Files (${files.length})</div>
        ${files.map(f => `
            <div class="memory-item" style="cursor:pointer" onclick="showFileContent(this, \`${escapeHtml(f.content || '').replace(/`/g, '\\`')}\`)">
                <div style="display:flex;align-items:center;gap:8px">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                    <span style="font-size:13px;font-weight:500">${f.file_path}</span>
                    <span style="font-size:11px;color:var(--text-muted);margin-left:auto">${f.language}</span>
                </div>
            </div>
        `).join('')}
    `;
}

function showFileContent(el, content) {
    let pre = el.querySelector('pre');
    if (pre) {
        pre.remove();
        return;
    }
    pre = document.createElement('pre');
    pre.style.cssText = 'margin-top:8px;font-size:12px;max-height:300px;overflow:auto;background:var(--code-bg);padding:12px;border-radius:8px';
    pre.innerHTML = `<code>${escapeHtml(content)}</code>`;
    el.appendChild(pre);
}

// --- File Upload ---
let attachedFile = null;

async function handleFileUpload(input) {
    const file = input.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    try {
        const res = await fetch(`${API}/api/upload`, {
            method: 'POST',
            headers: {'Authorization': `Bearer ${localStorage.getItem('azuriel_token')}`},
            body: formData
        });
        const data = await res.json();
        if (data.success) {
            attachedFile = data;
            const msgInput = document.getElementById('message-input');
            msgInput.value = `[Attached: ${data.filename}]\n\n${msgInput.value}`;
            document.getElementById('agent-indicator').textContent = `File attached: ${data.filename} (${(data.size/1024).toFixed(1)}KB)`;
        }
    } catch (err) {
        console.error('Upload failed:', err);
    }
    input.value = '';
}

// --- Init ---
document.addEventListener('DOMContentLoaded', checkAuth);
