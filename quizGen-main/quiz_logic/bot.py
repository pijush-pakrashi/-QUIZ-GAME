import os
import time
import logging

import google.generativeai as genai
from dotenv import load_dotenv

from langchain_community.vectorstores import FAISS
from langchain_core.embeddings import Embeddings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -------------------------------------------------------
# Load .env
# -------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

api_key = os.getenv("GOOGLE_KEY")

if not api_key:
    raise ValueError("Please set your GOOGLE_KEY environment variable.")

genai.configure(api_key=api_key)

# -------------------------------------------------------
# Paths
# -------------------------------------------------------

VECTORSTORE_DIR = os.path.join(BASE_DIR, "faq_index")
METADATA_PATH = os.path.join(VECTORSTORE_DIR, "metadata.json")

# -------------------------------------------------------
# Models
# -------------------------------------------------------

GENERATION_MODEL = "gemini-2.5-flash"

# Updated embedding model
EMBEDDING_MODEL = "models/gemini-embedding-001"

# -------------------------------------------------------
# Embeddings wrapper
# -------------------------------------------------------

class GeminiEmbeddings(Embeddings):

    def __init__(
        self,
        model=EMBEDDING_MODEL,
        batch_size=8,
        sleep_between_batches=0.0,
    ):
        self._model = model
        self.batch_size = batch_size
        self.sleep_between_batches = sleep_between_batches

    def embed_documents(self, texts, batch_size=None):

        if batch_size is None:
            batch_size = self.batch_size

        embeddings = []

        for i in range(0, len(texts), batch_size):

            batch = texts[i:i + batch_size]

            for text in batch:

                response = genai.embed_content(
                    model=self._model,
                    content=text,
                )

                if isinstance(response, dict):
                    embeddings.append(response["embedding"])
                else:
                    embeddings.append(response.embedding)

            if self.sleep_between_batches:
                time.sleep(self.sleep_between_batches)

        return embeddings

    def embed_query(self, text):

        response = genai.embed_content(
            model=self._model,
            content=text,
        )

        if isinstance(response, dict):
            return response["embedding"]

        return response.embedding


embeddings = GeminiEmbeddings()

# -------------------------------------------------------
# Load Vector Store
# -------------------------------------------------------

try:

    vectorstore = FAISS.load_local(
        VECTORSTORE_DIR,
        embeddings,
        allow_dangerous_deserialization=True,
    )

    logger.info("Loaded FAISS index successfully.")

except Exception as e:

    logger.exception(
        "Unable to load FAISS index: %s",
        e,
    )

    vectorstore = None

# -------------------------------------------------------
# Gemini Model
# -------------------------------------------------------

try:

    _generative_model = genai.GenerativeModel(
        GENERATION_MODEL
    )

except Exception as e:

    logger.exception(e)

    _generative_model = None

# -------------------------------------------------------
# Startup Embedding Check
# -------------------------------------------------------

_embedding_mismatch = False
_index_expected_dim = None

try:

    if vectorstore:

        index_dim = vectorstore.index.d

        _index_expected_dim = index_dim

        emb = embeddings.embed_query("hello")

        emb_dim = len(emb)

        if emb_dim != index_dim:

            _embedding_mismatch = True

            logger.error(
                "Embedding mismatch: index=%s current=%s",
                index_dim,
                emb_dim,
            )

except Exception as e:

    logger.exception(e)

# -------------------------------------------------------
# Response Parser
# -------------------------------------------------------

def _parse_genai_response(resp):

    try:

        if getattr(resp, "text", None):
            return resp.text.strip()

        if getattr(resp, "output_text", None):
            return resp.output_text.strip()

        if isinstance(resp, dict):

            if "text" in resp:
                return str(resp["text"]).strip()

            if "output_text" in resp:
                return str(resp["output_text"]).strip()

            if "candidates" in resp:

                candidate = resp["candidates"][0]

                if isinstance(candidate, dict):

                    if "text" in candidate:
                        return candidate["text"].strip()

                    if "output_text" in candidate:
                        return candidate["output_text"].strip()

        return str(resp)

    except Exception:

        return str(resp)

# -------------------------------------------------------
# Chatbot
# -------------------------------------------------------

def ask_chatbot(user_query: str, top_k: int = 5) -> dict:

    if not user_query or not user_query.strip():
        return {
            "answer": "Please provide a question.",
            "sources": [],
        }

    if vectorstore is None:
        return {
            "answer": "FAQ knowledge base is not available. Please rebuild it by running load_faqs.py.",
            "sources": [],
        }

    if _embedding_mismatch:
        return {
            "answer": (
                f"Embedding dimension mismatch detected.\n\n"
                f"Index dimension : {_index_expected_dim}\n"
                f"Current embedding model : {EMBEDDING_MODEL}\n\n"
                "Delete the existing faq_index folder and run:\n"
                "python load_faqs.py"
            ),
            "sources": [],
        }

    # --------------------------------------------------
    # Similarity Search
    # --------------------------------------------------

    try:

        docs = vectorstore.similarity_search(
            user_query,
            k=top_k,
        )

    except AssertionError:

        return {
            "answer": (
                "Vector dimension mismatch.\n"
                "Please delete faq_index and rebuild it using load_faqs.py."
            ),
            "sources": [],
        }

    except Exception as e:

        logger.exception(e)

        return {
            "answer": f"Error while searching FAQ: {e}",
            "sources": [],
        }

    snippets = []
    sources = []

    for index, doc in enumerate(docs, start=1):

        text = getattr(doc, "page_content", str(doc))

        snippets.append(f"[{index}] {text}")

        sources.append(
            {
                "index": index,
                "text": text,
            }
        )

    context = "\n\n".join(snippets)

    prompt = f"""
You are an intelligent assistant for an online Quiz Platform.

Use ONLY the FAQ context below to answer.

If the answer exists inside the FAQ,
answer naturally.

If the answer is partially available,
you may slightly elaborate using general knowledge.

If the user asks something completely unrelated to this quiz platform,
reply with a short funny sarcastic response and redirect them back toward the platform.

If the user asks a current affairs question,
answer correctly but encourage them to practice similar questions on this quiz platform.

------------------------

FAQ

{context}

------------------------

User Question:

{user_query}

Answer:
"""

    # --------------------------------------------------
    # Generate Response
    # --------------------------------------------------

    try:

        if _generative_model:

            response = _generative_model.generate_content(
                prompt
            )

        else:

            response = genai.generate_content(
                model=GENERATION_MODEL,
                prompt=prompt,
            )

        answer = _parse_genai_response(response)

        return {
            "answer": answer,
            "sources": sources,
        }

    except Exception as e:

        logger.exception(e)

        return {
            "answer": f"Gemini Error: {e}",
            "sources": sources,
        }