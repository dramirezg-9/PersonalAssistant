from typing import TypedDict
from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama
from orchestrator.config import settings


class EmailState(TypedDict):
    email_id: str
    subject: str
    sender: str
    body: str
    classification_enabled: bool
    action: str | None


llm = ChatOllama(base_url=settings.ollama_url, model=settings.ollama_model)


def classify(state: EmailState) -> EmailState:
    if not state["classification_enabled"]:
        state["action"] = None
        return state

    prompt = (
        f"Classify this email and decide on a single action to take.\n"
        f"Subject: {state['subject']}\n"
        f"From: {state['sender']}\n"
        f"Body: {state['body'][:500]}\n\n"
        f"Reply with one of: reply, archive, flag, ignore"
    )
    response = llm.invoke(prompt)
    state["action"] = response.content.strip().lower()
    return state


def execute_action(state: EmailState) -> EmailState:
    # TODO: implement action handlers (reply, archive, flag, etc.)
    if state["action"]:
        print(f"[{state['email_id']}] Action: {state['action']}")
    return state


def build_email_graph() -> StateGraph:
    graph = StateGraph(EmailState)
    graph.add_node("classify", classify)
    graph.add_node("execute", execute_action)
    graph.set_entry_point("classify")
    graph.add_edge("classify", "execute")
    graph.add_edge("execute", END)
    return graph.compile()


email_graph = build_email_graph()
