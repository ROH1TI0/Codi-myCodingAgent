from langchain_core.messages import AIMessage


class ScriptedModel:
    """Replays responses in order, then repeats the last one (e.g. a final answer after a nudge)."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0
        self.seen = []

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        self.seen.append(messages)
        self.calls += 1
        if not self.responses:
            raise StopIteration
        return self.responses[min(self.calls, len(self.responses)) - 1]


def call(name, args, id="call-1"):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": id}])
