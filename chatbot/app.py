import os
from flask import Flask, render_template, request
from dotenv import load_dotenv
import numpy as np
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.prompts import PromptTemplate
from langchain_groq import ChatGroq
from langchain.chains import create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
import pandas as pd
import json

# Charger les variables d'environnement (ex: GROQ_API_KEY)
load_dotenv()

app = Flask(__name__, template_folder="templates", static_folder="static")

# --- Initialisation du Chatbot (exécuté une seule fois au démarrage) ---

print("Initialisation du chatbot...")

# 1. Charger les textes depuis le dossier /data
all_texts = []
DATA_FOLDER = "data"
for filename in os.listdir(DATA_FOLDER):
    path = os.path.join(DATA_FOLDER, filename)
    if filename.lower().endswith(".txt"):
        try:
            with open(path, encoding="utf-8") as f:
                all_texts.append(f.read())
        except Exception as e:
            print(f"Erreur lecture TXT {filename}: {e}")
    elif filename.lower().endswith(".csv"):
        try:
            # Lire le CSV en texte (conserve l'en-tête)
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
            text = f"=== FICHIER: {filename} ===\n" + df.to_csv(index=False)
            all_texts.append(text)
        except Exception as e:
            print(f"Erreur lecture CSV {filename}: {e}")
    elif filename.lower().endswith(".json"):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            text = f"=== FICHIER: {filename} ===\n" + json.dumps(data, ensure_ascii=False, indent=2)
            all_texts.append(text)
        except Exception as e:
            print(f"Erreur lecture JSON {filename}: {e}")

# 2. Découper le texte en chunks
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=100
)
chunks = text_splitter.split_text("\n\n".join(all_texts))

# 3. Générer des embeddings et créer le VectorStore
print("Création des embeddings et du vector store...")
embedding_model = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
vectorstore = FAISS.from_texts(chunks, embedding_model)
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

# 4. Définir le modèle LLM via Groq
try:
    # Solution temporaire : passer la clé directement
    # Remplacez "VOTRE_CLE_API_GROQ" par votre vraie clé
    api_key = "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"

    llm = ChatGroq(
        api_key=api_key,
        model="llama-3.3-70b-versatile", # ou "llama-3.3-70b-versatile"
        temperature=0.7,
        max_tokens=1024
    )
except Exception as e:
    print(f"Erreur lors de l'initialisation du LLM Groq. Vérifiez votre clé API. Erreur: {e}")
    llm = None

# 5. Créer la chaîne RAG (Recherche + Génération)
prompt_template = PromptTemplate.from_template(
    """Tu es un assistant spécialisé dans les affectations des professeurs en classes préparatoires (CPGE).
Utilise uniquement les informations présentes dans les documents fournis dans <context> pour répondre.
Ne fabrique aucune information hors des documents. Si l'information manque, indique-le clairement.

Instructions :
- Réponds en français, de façon claire et structurée.
- Si la requête est ambiguë, demande une précision.
si l'information est montionneée dans les documents plus qu'une fois c'est normal,ce n'est pas un error.
ne donne pas une reponse contient des fleches (->).
Tu peus donner des informations supplementaires a propos CPGE si tu les connais et si elles sont en rapport avec la question.
<context>
{context}
</context>

Question : {input}

Réponse :
"""
)

question_answer_chain = create_stuff_documents_chain(llm, prompt_template)
rag_chain = create_retrieval_chain(retriever, question_answer_chain)

print("Chatbot prêt.")

# --- Routes de l'application Flask ---

@app.route("/")
def index():
    """Affiche la page principale du chat."""
    return render_template("chat.html")

@app.route("/get", methods=["POST"])
def chat():
    """Reçoit un message de l'utilisateur et retourne la réponse du chatbot."""
    if not llm or not rag_chain:
        return "Erreur: Le chatbot n'est pas correctement initialisé."
        
    try:
        msg = request.form["msg"]
        print(f"Message reçu: {msg}")
        
        response = rag_chain.invoke({"input": msg})
        answer = response.get("answer", "Je n'ai pas pu générer de réponse.")
        
        print(f"Réponse générée: {answer}") 
        return str(answer)
    except Exception as e:
        print(f"Erreur lors de l'invocation de la chaîne RAG: {e}")
        return "Désolé, une erreur est survenue lors du traitement de votre demande."

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)