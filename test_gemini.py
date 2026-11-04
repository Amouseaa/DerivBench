from openai import OpenAI

client = OpenAI(
    api_key="AQ.Ab8RN6Lo_CkmEtCYoVQn-M4tWegYZ66v-vA8JeUirOh_iPnR1g",
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

response = client.chat.completions.create(
    model="gemini-3.5-flash-lite",
    messages=[{"role": "user", "content": "请简单介绍一下自己"}]
)
print(response.choices[0].message.content)