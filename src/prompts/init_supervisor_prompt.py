from langchain_core.messages import SystemMessage


def get_system_message() -> SystemMessage:

    content = (
        """
        A supervisor agent calls other agents as tools. The “tool” agents don’t talk to the user directly — they just run their task and return results.
        """
    )
    return SystemMessage(content=content)

