
import ollama
import json
import math
from pdf_reader import extract_text_from_pdf


# ==========================================
# STEP 1: SPLIT TEXT INTO CHUNKS
# ==========================================

def split_text(text, chunk_size=200, overlap=30):

    words = text.split()
    chunks = []

    start = 0

    while start < len(words):

        end = start + chunk_size

        chunk = " ".join(words[start:end])

        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


# ==========================================
# STEP 2: GENERATE EMBEDDINGS
# ==========================================

def get_embedding(text):

    response = ollama.embed(
        model="nomic-embed-text",
        input=text
    )

    return response.embeddings[0]


# ==========================================
# STEP 3: PROCESS PDF
# ==========================================

def process_pdf(pdf_path):

    with open(pdf_path, "rb") as pdf_file:

        text = extract_text_from_pdf(pdf_file)

    if not text.strip():

        print("No text extracted from PDF.")
        return

    chunks = split_text(text)

    print("\nTotal words:", len(text.split()))
    print("Total chunks:", len(chunks))

    stored_data = []

    for i, chunk in enumerate(chunks):

        print(f"Processing chunk {i + 1}/{len(chunks)}")

        embedding = get_embedding(chunk)

        stored_data.append({

            "chunk_id": i,
            "text": chunk,
            "embedding": embedding

        })

    with open("vector_store.json", "w", encoding="utf-8") as file:

        json.dump(stored_data, file)

    print("\nPDF processing completed!")
    print("Embeddings saved successfully.")


# ==========================================
# STEP 4: COSINE SIMILARITY
# ==========================================

def cosine_similarity(vector_a, vector_b):

    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(sum(a * a for a in vector_a))

    magnitude_b = math.sqrt(sum(b * b for b in vector_b))

    if magnitude_a == 0 or magnitude_b == 0:

        return 0

    return dot_product / (magnitude_a * magnitude_b)


# ==========================================
# STEP 5: SEMANTIC SEARCH
# ==========================================

def search_pdf(question, top_k=3):

    question_embedding = get_embedding(question)

    with open("vector_store.json", "r", encoding="utf-8") as file:

        stored_data = json.load(file)

    results = []

    for item in stored_data:

        score = cosine_similarity(
            question_embedding,
            item["embedding"]
        )

        results.append({

            "chunk_id": item["chunk_id"],
            "text": item["text"],
            "score": score

        })

    results.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    return results[:top_k]


# ==========================================
# STEP 6: GENERATE ANSWER USING LLAMA
# ==========================================

def generate_answer(question):

    # Search relevant PDF information

    results = search_pdf(question, top_k=3)

    if not results:

        return "No information found in the PDF."

    # Collect PDF text

    context = ""

    for result in results:

        context += result["text"] + "\n\n"

    # Send information to Llama

    response = ollama.chat(

        model="llama3.2:1b",

        messages=[

            {
                "role": "system",

                "content": """
                You are a helpful PDF assistant.

                Answer using only the provided PDF information.

                Do not invent information.

                If the answer is not available in the PDF,
                clearly say that the PDF does not contain
                enough information.

                Give simple and clear explanations.
                """
            },

            {
                "role": "user",

                "content": f"""
                PDF INFORMATION:

                {context}

                QUESTION:

                {question}

                Provide the answer.
                """
            }

        ]

    )

    return response["message"]["content"]


# ==========================================
# STEP 7: MAIN PROGRAM
# ==========================================

if __name__ == "__main__":

    print("\n================================")
    print("     OFFLINE AI ASSISTANT")
    print("================================")

    print("\n1. Process a new PDF")
    print("2. Ask questions about PDF")

    choice = input("\nEnter your choice: ")

    if choice == "1":

        pdf_path = input(
            "\nEnter PDF file path: "
        ).strip().strip('"')

        try:

            process_pdf(pdf_path)

        except FileNotFoundError:

            print("PDF file not found. Check the file path.")

        except Exception as error:

            print("Error:", error)

    elif choice == "2":

        print("\nPDF Assistant is ready!")
        print("Type 'exit' to stop.")

        while True:

            question = input("\nYou: ")

            if question.lower().strip() == "exit":

                print("Goodbye!")
                break

            try:

                answer = generate_answer(question)

                print("\nAI Assistant:", answer)

            except FileNotFoundError:

                print("\nVector store not found.")
                print("Please process a PDF first.")
                break

            except Exception as error:

                print("\nError:", error)

    else:

        print("\nInvalid choice. Please enter 1 or 2.")
