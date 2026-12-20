import json

from src.llm.base import BaseLLM
from src.llm.factory import LLMFactory

from src.tools.tool_definitions import GOLD_RATE_TOOL
from src.tools.tool_executor import execute_tool
from src.models.gold_silver_rate import GoldSilverRate


class GoldRateAgent:

    def __init__(self):
        self.llm: BaseLLM = LLMFactory.create()
        self.system_prompt = """
You are a Gold Rate Social Media Agent.

Your job is to help create accurate gold and silver
rate posts for Instagram.

Important rules:

1. Never invent gold or silver rates.
2. If current rates are required, you must use the
   available gold-rate tool.
3. Do not assume that your training data contains
   today's rates.
4. Accuracy is more important than completing the post.
        """

    def run(self, user_request: str) -> GoldSilverRate:
        messages = [
            {
                "role": "system",
                "content": self.system_prompt
            },
            {
                "role": "user",
                "content": user_request
            }
        ]

        response = self.llm.chat(messages=messages, tools=[GOLD_RATE_TOOL])
        assistant_message = response.choices[0].message

        # The tool already returns a validated GoldSilverRate, so use it
        # directly. Asking the model to re-type the numbers was the step
        # that failed (wrong JSON types, or a second tool call Groq rejects),
        # and it could also have changed the rates.
        for tool_call in assistant_message.tool_calls or []:
            arguments = json.loads(tool_call.function.arguments or "{}")
            tool_result = execute_tool(
                tool_name=tool_call.function.name,
                arguments=arguments,
            )

            if isinstance(tool_result, GoldSilverRate):
                return tool_result

        # The model did not call the tool. Rates must come from the tool,
        # never from the model, so call it directly.
        print("[AGENT       ] Model did not call the gold-rate tool; calling it directly")
        tool_result = execute_tool(
            tool_name=GOLD_RATE_TOOL["function"]["name"],
            arguments={},
        )

        if not isinstance(tool_result, GoldSilverRate):
            raise TypeError(
                f"Gold-rate tool returned {type(tool_result).__name__}, expected GoldSilverRate"
            )

        return tool_result
