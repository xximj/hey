from openai import OpenAI


def ask(config, messages):
    client = OpenAI(api_key=config["api_key"])
    completion = client.chat.completions.create(
        model=config["model"],
        messages=messages,
    )
    if not completion.choices:
        return None
    return completion.choices[0].message.content
