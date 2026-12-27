"""Scripted stand-in for Gemini, so LLM code paths are tested without a key."""
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


class ScriptedLLM(GenericFakeChatModel):
    seen: list = []

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, *args, **kwargs):
        self.seen.append(messages)
        return super()._generate(messages, *args, **kwargs)


def scripted(*replies):
    return ScriptedLLM(messages=iter([AIMessage(content=r) if isinstance(r, str) else r for r in replies]),
                       seen=[])


class BrokenLLM(ScriptedLLM):
    def _generate(self, *args, **kwargs):
        raise TimeoutError("simulated API failure")


def broken():
    return BrokenLLM(messages=iter([]))
