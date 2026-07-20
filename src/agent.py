"""The agentic core: wires Claude + tools into a self-directed loop.

The interesting part is that we do NOT hand-write the request → execute →
loop cycle. The Anthropic SDK's ``tool_runner`` drives it: Claude decides which
tools to call, the runner executes them, feeds the results back, and repeats
until Claude produces a final answer. That is what makes this *agentic* rather
than a single question-and-answer call.
"""

from __future__ import annotations

from typing import Iterator

import anthropic

from .tools import CUSTOM_TOOLS

MODEL = "claude-opus-4-8"

SYSTEM_PROMPT = """\
You are a research assistant that completes tasks by reasoning and using tools.

Your available tools:
- web_search: look up current information on the internet.
- web_fetch: read the full content of a specific URL already in the conversation.
- calculate: do exact arithmetic (always prefer this over mental math).
- save_note / read_notes: your persistent memory across turns and sessions.

Work like a diligent analyst:
1. Check your notes for relevant prior context before starting.
2. Break the task into steps and use tools to gather what you need.
3. Save durable findings worth remembering.
4. Finish with a clear, well-organized answer that cites what you found.
"""

# Server-side tools: run on Anthropic's infrastructure, no local code needed.
# The runner accepts these raw dicts alongside the decorated custom tools.
# web_fetch only reads URLs already present in the conversation (e.g. ones
# web_search surfaced), so the two work as a pair: search to find, fetch to read.
WEB_SEARCH_TOOL = {"type": "web_search_20260209", "name": "web_search", "max_uses": 5}
WEB_FETCH_TOOL = {"type": "web_fetch_20260209", "name": "web_fetch", "max_uses": 5}


class ResearchAgent:
    """A stateful, multi-turn agent backed by Claude and a set of tools."""

    def __init__(self, client: anthropic.Anthropic | None = None) -> None:
        self.client = client or anthropic.Anthropic()
        self.tools = [*CUSTOM_TOOLS, WEB_SEARCH_TOOL, WEB_FETCH_TOOL]
        # The conversation history — the API is stateless, so we resend it.
        self.messages: list[dict] = []

    def stream(self, user_message: str) -> Iterator[str]:
        """Run one full agentic turn, yielding text as the model produces it.

        The tool loop may take several model calls (search → read → reason);
        this yields the visible text from each of them in order.
        """
        self.messages.append({"role": "user", "content": user_message})

        runner = self.client.beta.messages.tool_runner(
            model=MODEL,
            max_tokens=8000,
            system=SYSTEM_PROMPT,
            thinking={"type": "adaptive"},
            tools=self.tools,
            messages=self.messages,
            stream=True,
        )

        # With stream=True each iteration of the runner yields a message stream
        # for one turn of the loop. We surface its text deltas, then mirror the
        # completed turn into our own history so the next call continues it.
        for message_stream in runner:
            for event in message_stream:
                if event.type == "content_block_delta" and event.delta.type == "text_delta":
                    yield event.delta.text
            message = message_stream.get_final_message()
            self.messages.append({"role": "assistant", "content": message.content})
            tool_response = runner.generate_tool_call_response()
            if tool_response is not None:
                self.messages.append(tool_response)

    def ask(self, user_message: str) -> str:
        """Run one agentic turn and return the final text answer as a string."""
        return "".join(self.stream(user_message)).strip()
