import json
import re
from agents.base_agent import BaseAgent
from agents.coder_agent import CoderAgent
from agents.builder_agent import BuilderAgent
from agents.researcher_agent import ResearcherAgent
from agents.debugger_agent import DebuggerAgent
from agents.system_agent import SystemAgent
from database import DB


class Orchestrator(BaseAgent):
    name = "orchestrator"
    description = "Main brain that analyzes prompts and routes to specialized agents"
    system_prompt = """You are the Orchestrator - the main brain of AZURIEL AI. Your job is to analyze user prompts and decide which specialized agent(s) should handle them.

Available agents:
1. "coder" - Writing, editing, refactoring code
2. "builder" - Creating full projects from scratch
3. "researcher" - Web search, research, gathering information
4. "debugger" - Finding and fixing bugs
5. "system" - Shell commands, installations, configs

Analyze the user's message and respond with ONLY a JSON object (no other text):
{
    "agents": ["agent_name"],
    "task_summary": "brief description of what to do",
    "needs_search": true/false,
    "needs_file_ops": true/false,
    "project_name": "name if building a project, null otherwise"
}

Examples:
- "Build me a todo app in React" -> {"agents": ["builder"], "task_summary": "Build a React todo application", "needs_search": false, "needs_file_ops": true, "project_name": "react-todo-app"}
- "What is the best database for my app?" -> {"agents": ["researcher"], "task_summary": "Research best database options", "needs_search": true, "needs_file_ops": false, "project_name": null}
- "Fix this bug in my code: ..." -> {"agents": ["debugger"], "task_summary": "Debug and fix code issue", "needs_search": false, "needs_file_ops": false, "project_name": null}
- "Write a Python function that..." -> {"agents": ["coder"], "task_summary": "Write Python function", "needs_search": false, "needs_file_ops": false, "project_name": null}
- "Build me a blog with React and research best SEO practices" -> {"agents": ["builder", "researcher"], "task_summary": "Build React blog with SEO research", "needs_search": true, "needs_file_ops": true, "project_name": "react-blog"}

RESPOND WITH ONLY THE JSON OBJECT. No markdown, no explanation."""

    def __init__(self):
        super().__init__()
        self.agents = {
            "coder": CoderAgent(),
            "builder": BuilderAgent(),
            "researcher": ResearcherAgent(),
            "debugger": DebuggerAgent(),
            "system": SystemAgent(),
        }

    def route(self, user_message, conversation_history=None, search_results=None):
        # Step 1: Analyze the prompt
        routing = self.think(user_message, conversation_history=conversation_history)
        routing_content = routing["content"]

        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', routing_content, re.DOTALL)
            if json_match:
                plan = json.loads(json_match.group())
            else:
                plan = {"agents": ["coder"], "task_summary": user_message, "needs_search": False, "needs_file_ops": False, "project_name": None}
        except (json.JSONDecodeError, AttributeError):
            plan = {"agents": ["coder"], "task_summary": user_message, "needs_search": False, "needs_file_ops": False, "project_name": None}

        agent_names = plan.get("agents", ["coder"])
        project_name = plan.get("project_name")
        task_summary = plan.get("task_summary", user_message)

        # Step 2: Build context
        context_parts = []
        if search_results:
            context_parts.append(f"Web Search Results:\n{search_results}")

        # Get relevant memories
        memories = DB.search_memory(user_message[:100])
        if memories:
            mem_text = "\n".join([f"- {m['key']}: {m['value']}" for m in memories[:5]])
            context_parts.append(f"Relevant Memories:\n{mem_text}")

        context = "\n\n".join(context_parts) if context_parts else None

        # Step 3: Execute with selected agents
        results = []
        tools_used = []

        for agent_name in agent_names:
            agent = self.agents.get(agent_name)
            if not agent:
                continue

            tools_used.append(agent_name)
            result = agent.think(user_message, context=context, conversation_history=conversation_history)
            results.append(result)

        # Step 4: Combine results
        if len(results) == 1:
            final = results[0]
        elif len(results) > 1:
            combined = "\n\n---\n\n".join([
                f"**[{r['agent'].upper()} Agent]**\n\n{r['content']}"
                for r in results
            ])
            total_tokens = sum(r.get("tokens", 0) for r in results)
            final = {
                "content": combined,
                "agent": ", ".join(agent_names),
                "tokens": total_tokens,
                "duration_ms": sum(r.get("duration_ms", 0) for r in results)
            }
        else:
            # Fallback: use coder agent
            final = self.agents["coder"].think(user_message, context=context, conversation_history=conversation_history)
            tools_used = ["coder"]

        final["tools_used"] = tools_used
        final["project_name"] = project_name
        final["task_summary"] = task_summary

        return final

    def get_agent_info(self):
        return [
            {"name": name, "description": agent.description, "status": "active"}
            for name, agent in self.agents.items()
        ]
