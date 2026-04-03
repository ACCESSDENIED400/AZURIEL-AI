import time
from groq import Groq
from config import Config
from database import DB


class BaseAgent:
    name = "base"
    description = "Base agent"
    system_prompt = "You are a helpful AI assistant."

    def __init__(self):
        self.client = Groq(api_key=Config.GROQ_API_KEY)
        self.model = Config.DEFAULT_MODEL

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
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=Config.MAX_TOKENS,
                temperature=0.7
            )
            result = response.choices[0].message.content
            duration = int((time.time() - start) * 1000)
            tokens = response.usage.total_tokens if response.usage else 0

            DB.log_agent(self.name, "think", user_message[:200], result[:500], "success", duration)

            return {
                "content": result,
                "agent": self.name,
                "tokens": tokens,
                "duration_ms": duration
            }
        except Exception as e:
            duration = int((time.time() - start) * 1000)
            DB.log_agent(self.name, "think", user_message[:200], str(e), "error", duration)
            return {
                "content": f"Error from {self.name}: {str(e)}",
                "agent": self.name,
                "tokens": 0,
                "duration_ms": duration
            }
