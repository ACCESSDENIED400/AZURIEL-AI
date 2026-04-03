import time
from config import Config
from database import DB


class BaseAgent:
    name = "base"
    description = "Base agent"
    system_prompt = "You are a helpful AI assistant."

    def __init__(self):
        self.provider = Config.AI_PROVIDER

    def _call_ollama(self, messages):
        import ollama
        response = ollama.chat(
            model=Config.OLLAMA_MODEL,
            messages=messages,
            options={"num_predict": Config.MAX_TOKENS}
        )
        return {
            "content": response['message']['content'],
            "tokens": response.get('eval_count', 0) + response.get('prompt_eval_count', 0)
        }

    def _call_groq(self, messages):
        from groq import Groq
        client = Groq(api_key=Config.GROQ_API_KEY)
        response = client.chat.completions.create(
            model=Config.DEFAULT_MODEL,
            messages=messages,
            max_tokens=Config.MAX_TOKENS,
            temperature=0.7
        )
        return {
            "content": response.choices[0].message.content,
            "tokens": response.usage.total_tokens if response.usage else 0
        }

    def think(self, user_message, context=None, conversation_history=None):
        start = time.time()
        messages = [{"role": "system", "content": self.system_prompt}]

        if context:
            messages.append({"role": "system", "content": f"Additional context:\n{context}"})

        if conversation_history:
            for msg in conversation_history[-20:]:
                messages.append({"role": msg["role"], "content": msg["content"]})

        messages.append({"role": "user", "content": user_message})

        try:
            if self.provider == "ollama":
                try:
                    result = self._call_ollama(messages)
                except Exception:
                    result = self._call_groq(messages)
            else:
                try:
                    result = self._call_groq(messages)
                except Exception:
                    result = self._call_ollama(messages)

            duration = int((time.time() - start) * 1000)
            DB.log_agent(self.name, "think", user_message[:200], result["content"][:500], "success", duration)

            return {
                "content": result["content"],
                "agent": self.name,
                "tokens": result["tokens"],
                "duration_ms": duration
            }
        except Exception as e:
            duration = int((time.time() - start) * 1000)
            DB.log_agent(self.name, "think", user_message[:200], str(e), "error", duration)
            return {
                "content": f"Error: {str(e)}\n\nMake sure Ollama is running (ollama serve) or set GROQ_API_KEY in .env file.",
                "agent": self.name,
                "tokens": 0,
                "duration_ms": duration
            }
