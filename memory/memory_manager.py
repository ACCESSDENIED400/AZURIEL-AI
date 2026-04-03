from database import DB


class MemoryManager:
    @staticmethod
    def remember(key, value, mem_type="fact", importance=0.5):
        DB.save_memory(mem_type, key, value, importance)
        return {"saved": True, "key": key, "type": mem_type}

    @staticmethod
    def recall(query):
        results = DB.search_memory(query)
        if results:
            for mem in results:
                DB.save_memory(mem["type"], mem["key"], mem["value"], mem["importance"])
        return results

    @staticmethod
    def recall_all(mem_type=None):
        return DB.get_memories(mem_type)

    @staticmethod
    def get_context_for_prompt(user_message):
        memories = DB.search_memory(user_message[:100])
        if not memories:
            return ""
        lines = ["Relevant memories:"]
        for m in memories[:5]:
            lines.append(f"- [{m['type']}] {m['key']}: {m['value']}")
        return "\n".join(lines)

    @staticmethod
    def auto_remember(conversation_id, user_message, ai_response):
        keywords = ["my name is", "i work", "i use", "i prefer", "remember that",
                     "i like", "i am", "i'm a", "always", "never"]
        msg_lower = user_message.lower()
        for kw in keywords:
            if kw in msg_lower:
                DB.save_memory("preference", f"user_said_{kw.replace(' ', '_')}",
                              user_message, importance=0.7)
                break
