from __future__ import annotations

from typing import Any, Dict

from langchain.chat_models import init_chat_model
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import (
    PromptTemplate,
    ChatPromptTemplate,
    MessagesPlaceholder,
)
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.chat_history import InMemoryChatMessageHistory

from hyprai.config import load_env, ensure_google_api_key
from hyprai.tools import get_all_tools
from langchain_core.tools import tool
from langchain_mcp_adapters.tools import to_fastmcp
from mcp.server.fastmcp import FastMCP

from hyprai.utils.logging import setup_logging, get_logger

PROMPT_TEMPLATE = (
    """
You are an AI agent that controls the Hyprland window manager.
You can execute commands using the available tools.
Answer the user's request by thinking step-by-step and using the tools provided.
Always check if an application is already running before trying to launch it.
When asked to control music, assume the user is talking about Spotify.

You have access to the following tools:

{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Begin!
"""
).strip()


def build_agent_executor(prompt_google: bool = True) -> Any:
    """Create a LangChain ReAct agent executor with optional API key prompting.

    Args:
        prompt_google: If True, interactively prompt for GOOGLE_API_KEY when missing.
            Set to False for non-interactive contexts like GUI apps.
    """
    # Initialize config and logging early
    load_env()
    setup_logging()
    log = get_logger(__name__)
    log.debug("Building agent executor (prompt_google=%s)", prompt_google)
    ensure_google_api_key(prompt=prompt_google)

    llm = init_chat_model("gemini-2.5-flash", model_provider="google_genai")
    tools = get_all_tools()
    log.debug("Loaded %d tools", len(tools))

    # Convert to a chat prompt that supports message history
    chat_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", PROMPT_TEMPLATE),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}\n\n{agent_scratchpad}"),
        ]
    )

    agent = create_react_agent(llm, tools, chat_prompt)
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=5,
    )
    log.debug("AgentExecutor created with max_iterations=5")

    # Simple in-memory chat history store keyed by session_id
    store: Dict[str, InMemoryChatMessageHistory] = {}

    def get_session_history(session_id: str) -> InMemoryChatMessageHistory:
        if session_id not in store:
            store[session_id] = InMemoryChatMessageHistory()
        return store[session_id]

    # Wrap with message history so prior turns are remembered
    return RunnableWithMessageHistory(
        executor,
        get_session_history,
        input_messages_key="input",
        history_messages_key="chat_history",
        output_messages_key="output",
    )


def run_cli() -> None:
    setup_logging()
    log = get_logger(__name__)
    print("Initializing Hyprland AI Agent...")
    agent_executor = build_agent_executor()
    print("Hyprland AI Agent is ready. Type your commands below.")
    print("Type 'exit' or 'quit' to end the session.")

    while True:
        try:
            user_input = input(">>> ")
            if user_input.lower() in {"exit", "quit"}:
                print("Exiting agent...")
                break
            if not user_input:
                continue
            # Single-session CLI memory
            log.info("CLI user input: %s", user_input)
            response = agent_executor.invoke(
                {"input": user_input},
                config={"configurable": {"session_id": "cli"}},
            )
            output = response.get("output") if isinstance(response, dict) else response
            log.info("CLI agent output: %s", output)
            print(f"Agent: {output}")
        except (KeyboardInterrupt, EOFError):
            print("\nExiting agent...")
            break
        except Exception as e:  # noqa: BLE001 - surface exceptions in CLI
            log.exception("An error occurred in CLI loop")
            print(f"An error occurred: {e}")


def run_mcp() -> None:
    setup_logging()
    log = get_logger(__name__)
    tools = get_all_tools()
    fastmcp_tools = [to_fastmcp(tool) for tool in tools]
    mcp = FastMCP("HyprAI Tools", tools=fastmcp_tools)
    log.info("Starting FastMCP with %d tools", len(fastmcp_tools))
    mcp.run(transport="stdio")
