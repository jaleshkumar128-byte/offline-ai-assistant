
import ollama

text = "Artificial Intelligence helps computers learn from data."

response = ollama.embed(
    model="nomic-embed-text",
    input=text
)

embedding = response.embeddings[0]

print("Original text:", text)
print("Embedding generated successfully!")
print("Number of values:", len(embedding))
print("First 10 values:", embedding[:10])
