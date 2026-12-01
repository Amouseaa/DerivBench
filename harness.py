# harness.py
import json
import time
import traceback
import os
from datetime import datetime, timezone
from typing import Any
from openai import OpenAI

# ============================================================
# ① 工具注册表 (Tool Registry)
# ============================================================
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "bs_price",
            "description": "Compute the Black-Scholes price for a European option.",
            "parameters": {
                "type": "object",
                "properties": {
                    "S": {"type": "number", "description": "Current stock price"},
                    "K": {"type": "number", "description": "Strike price"},
                    "T": {"type": "number", "description": "Time to expiry in years"},
                    "r": {"type": "number", "description": "Risk-free rate (annualized)"},
                    "sigma": {"type": "number", "description": "Volatility (annualized)"},
                    "option_type": {"type": "string", "enum": ["call", "put"]},
                },
                "required": ["S", "K", "T", "r", "sigma", "option_type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bs_delta",
            "description": "Compute Black-Scholes delta.",
            "parameters": {
                "type": "object",
                "properties": {
                    "S": {"type": "number"},
                    "K": {"type": "number"},
                    "T": {"type": "number"},
                    "r": {"type": "number"},
                    "sigma": {"type": "number"},
                    "option_type": {"type": "string", "enum": ["call", "put"]},
                },
                "required": ["S", "K", "T", "r", "sigma", "option_type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bs_gamma",
            "description": "Compute Black-Scholes gamma.",
            "parameters": {
                "type": "object",
                "properties": {
                    "S": {"type": "number"},
                    "K": {"type": "number"},
                    "T": {"type": "number"},
                    "r": {"type": "number"},
                    "sigma": {"type": "number"},
                },
                "required": ["S", "K", "T", "r", "sigma"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "american_pricer",
            "description": "Compute the price of an American-style option using a binomial tree. Use this when the task mentions early exercise or American options.",
            "parameters": {
                "type": "object",
                "properties": {
                    "S": {"type": "number"},
                    "K": {"type": "number"},
                    "T": {"type": "number"},
                    "r": {"type": "number"},
                    "sigma": {"type": "number"},
                    "option_type": {"type": "string", "enum": ["call", "put"]},
                },
                "required": ["S", "K", "T", "r", "sigma", "option_type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "garch_forecast",
            "description": "Fit a GARCH(1,1) model to historical returns and forecast future volatility.",
            "parameters": {
                "type": "object",
                "properties": {
                    "returns": {
                        "type": "array",
                        "items": {"type": "number"},
                        "description": "Historical daily returns (as decimals, e.g. 0.01)",
                    },
                    "horizon": {"type": "integer", "description": "Days ahead to forecast"},
                },
                "required": ["returns"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "simulate_dynamic_hedging",
            "description": "Simulate GBM price paths and dynamically rebalance a delta-hedge portfolio. Returns a JSON object containing 'pnl_std' (residual P&L standard deviation) and 'mean_pnl'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "S": {"type": "number", "description": "Current stock price"},
                    "K": {"type": "number", "description": "Strike price"},
                    "T": {"type": "number", "description": "Time to expiry in years"},
                    "r": {"type": "number", "description": "Risk-free rate (annualized)"},
                    "sigma": {"type": "number", "description": "Volatility (annualized)"},
                    "rebalance_freq": {"type": "integer", "description": "Rebalancing frequency in days. Default is 21."},
                    "n_paths": {"type": "integer", "description": "Number of Monte Carlo paths. Default is 500."},
                },
                "required": ["S", "K", "T", "r", "sigma"],
            },
        },
    },
    #added：
        {
        "type": "function",
        "function": {
            "name": "bs_vega",
            "description": "Compute Black-Scholes vega.",
            "parameters": {
                "type": "object",
                "properties": {
                    "S": {"type": "number"},
                    "K": {"type": "number"},
                    "T": {"type": "number"},
                    "r": {"type": "number"},
                    "sigma": {"type": "number"},
                },
                "required": ["S", "K", "T", "r", "sigma"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bs_theta",
            "description": "Compute Black-Scholes theta (time decay)."
            "The return value is the DAILY theta (per calendar day).", #new addition
            "parameters": {
                "type": "object",
                "properties": {
                    "S": {"type": "number"},
                    "K": {"type": "number"},
                    "T": {"type": "number"},
                    "r": {"type": "number"},
                    "sigma": {"type": "number"},
                    "option_type": {"type": "string", "enum": ["call", "put"]},
                },
                "required": ["S", "K", "T", "r", "sigma", "option_type"],
            },
        },
    },
]

# ============================================================
# ② 工具执行器 (Tool Executor)
# ============================================================
def execute_tool(name: str, arguments: dict) -> Any:
    try:
        from tools import (
            bs_price, bs_delta, bs_gamma, bs_vega, bs_theta,
            garch_forecast, american_pricer, simulate_dynamic_hedging
        )

        tool_map = {
            "bs_price": bs_price,
            "bs_delta": bs_delta,
            "bs_gamma": bs_gamma,
            "bs_vega": bs_vega,
            "bs_theta": bs_theta,
            "garch_forecast": garch_forecast,
            "american_pricer": american_pricer,
            "simulate_dynamic_hedging": simulate_dynamic_hedging,
        }

        if name not in tool_map:
            return f"ERROR: Unknown tool '{name}'."

        result = tool_map[name](**arguments)

        if isinstance(result, dict):
            return {
                k: (v.tolist() if hasattr(v, "tolist") else v)
                for k, v in result.items()
            }
        return result

    except TypeError as e:
        return f"ERROR: Invalid arguments for '{name}': {e}"
    except ValueError as e:
        return f"ERROR: {e}"
    except Exception as e:
        return f"ERROR: Unexpected failure in '{name}': {traceback.format_exc()}"


# ============================================================
# ③ Harness 主类
# ============================================================
DEFAULT_SYSTEM_PROMPT = """You are a Chief Macro Strategist and Risk Manager at a global investment bank.
Your job is to execute precise calculations and provide macroeconomic interpretations to institutional clients.

Rules:
1. You may call tools to compute prices, Greeks, or volatility.
2. You must call at least one tool before giving a final answer.
3. On each turn, either call a tool OR provide a final answer.
4. If a tool returns an ERROR, correct your arguments and retry.
5. After at most 3 tool-call turns, you MUST provide a final answer.
6. **CRITICAL: When the prompt asks for Qualitative Analysis, you MUST explain the MACROECONOMIC transmission mechanism.** Discuss factors like central bank policy paths, market liquidity, risk premiums, or macroeconomic growth expectations. Do NOT focus purely on option Greeks or mathematical convexity. You MUST provide a detailed, professional financial explanation in plain English.
7. On your final turn, output your full qualitative analysis first, and end with exactly this format:
   ANSWER: <numeric_value>

Example output for a macro shock:
"The rate hike increases the discount rate applied to the strike price, decreasing the present value of the strike and therefore lowering the call option's value. However, the forward price also drops. Net impact is negative. The option holder should reduce directional exposure.
ANSWER: -1.2345"

(Do NOT copy any example numbers. Calculate the answer based on the tool output.)
Always reason briefly about which tool to use before calling it."""


class AgentHarness:
    def __init__(
        self,
        model: str,
        api_key: str,
        base_url: str,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
        max_turns: int = 4,
        temperature: float = 0.3,
    ):
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.system_prompt = system_prompt
        self.max_turns = max_turns
        self.temperature = temperature

    def run(self, task_prompt: str, task_id: str = "unknown") -> dict:
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": task_prompt},
        ]

        transcript = {
            "task_id": task_id,
            "model": self.model,
            "task_prompt": task_prompt,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "turns": [],
            "final_answer": None,
            "total_turns": 0,
            "elapsed_seconds": None,
            "success": False,
        }

        t0 = time.time()

        for turn in range(self.max_turns):
            force_final = (turn == self.max_turns - 1)
            if force_final:
                messages.append({
                    "role": "user",
                    "content": "You have reached the maximum number of tool-call turns. "
                               "Provide your MACRO ANALYSIS text NOW, and then end with 'ANSWER: <value>'."
                })

            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=TOOL_SCHEMAS,
                    tool_choice="none" if force_final else "auto",
                    temperature=self.temperature,
                    max_tokens=1024,  # 👈 加上这一行！强制模型最多只说 1024 个 token
                )
            except Exception as e:
                transcript["turns"].append({
                    "turn": turn,
                    "error": f"API call failed: {e}",
                })
                break

            msg = response.choices[0].message

            if msg.tool_calls:
                turn_record = {"turn": turn, "assistant_text": msg.content, "tool_calls": []}
                messages.append(msg)

                for tc in msg.tool_calls:
                    tool_name = tc.function.name
                    try:
                        args = json.loads(tc.function.arguments)
                    except json.JSONDecodeError:
                        args = {}
                        tool_result = f"ERROR: Could not parse arguments as JSON: {tc.function.arguments}"
                    else:
                        tool_result = execute_tool(tool_name, args)

                    turn_record["tool_calls"].append({
                        "name": tool_name,
                        "arguments": args,
                        "result": tool_result,
                    })

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(tool_result) if not isinstance(tool_result, str) else tool_result,
                    })

                transcript["turns"].append(turn_record)
                continue

            transcript["turns"].append({
                "turn": turn,
                "assistant_text": msg.content,
                "tool_calls": [],
            })
            transcript["final_answer"] = msg.content
            transcript["success"] = True
            break

        transcript["total_turns"] = len(transcript["turns"])
        transcript["elapsed_seconds"] = round(time.time() - t0, 3)
        return transcript

def run_task(
    task_prompt: str,
    model: str = "deepseek-chat",
    api_key: str = "",
    base_url: str = "https://api.deepseek.com",
    task_id: str = "test",
) -> dict:
    harness = AgentHarness(model=model, api_key=api_key, base_url=base_url)
    return harness.run(task_prompt, task_id=task_id)

if __name__ == "__main__":
    import getpass  # <-- 导入 getpass 模块

    # 优先尝试从环境变量读取，如果没有，则提示手动输入
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    
    if not api_key:
        # 使用 getpass 安全输入，终端不会显示明文
        api_key = getpass.getpass("请输入你的 DeepSeek API Key (输入时不会显示): ")

    if not api_key:
        print("错误: 必须提供 API Key。")
        exit(1)

    result = run_task(
        task_prompt=(
            "Simulate a dynamic delta-hedging strategy for an at-the-money European call option "
            "with S=100, K=100, T=1.0, r=0.05, sigma=0.2. "
            "Use a rebalancing frequency of 21 days. "
            "What is the residual P&L standard deviation (pnl_std)? "
            "Report the final value rounded to 4 decimal places."
        ),
        api_key=api_key,
        base_url="https://api.deepseek.com",
        model="deepseek-chat",
        task_id="test_dynamic_hedging",
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))