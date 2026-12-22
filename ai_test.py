
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:1234/v1",
    api_key="lm-studio"
)

print("JARVIS AI connected to Qwen!")
print("Type 'exit' to stop.\n")

while True:
    question = input("YOU: ")

    if question.lower() == "exit":
        break

    response = client.chat.completions.create(
        model="qwen/qwen3-vl-4b",
        messages=[
            {"role": "system", "content": "You are JARVIS, a helpful personal AI assistant. Speak naturally, clearly, and concisely."},
            {"role": "user", "content": question}
        ],
        temperature=0.7,
    )

    print("\nJARVIS:", response.choices[0].message.content)
    print()
