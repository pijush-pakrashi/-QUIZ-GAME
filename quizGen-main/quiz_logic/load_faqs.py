# load_faqs.py

import os
import json
import time
import shutil
import logging

import google.generativeai as genai
from dotenv import load_dotenv

from langchain_community.vectorstores import FAISS
from langchain_core.embeddings import Embeddings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -------------------------------------------------------
# Project Paths
# -------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

API_KEY = os.getenv("GOOGLE_KEY")

if not API_KEY:
    raise RuntimeError("Please set the GOOGLE_KEY environment variable.")

genai.configure(api_key=API_KEY)

FAQ_FILE = os.path.join(BASE_DIR, "quiz_faq.json")

VECTORSTORE_DIR = os.path.join(BASE_DIR, "faq_index")

METADATA_PATH = os.path.join(
    VECTORSTORE_DIR,
    "metadata.json"
)

# -------------------------------------------------------
# Gemini Models
# -------------------------------------------------------

EMBEDDING_MODEL = "models/gemini-embedding-001"

# -------------------------------------------------------
# Embeddings Wrapper
# -------------------------------------------------------

class GeminiEmbeddings(Embeddings):

    def __init__(
        self,
        model=EMBEDDING_MODEL,
        batch_size=8,
        sleep_between_batches=0.05,
    ):
        self._model = model
        self.batch_size = batch_size
        self.sleep_between_batches = sleep_between_batches

    def embed_documents(self, texts, batch_size=None):

        if batch_size is None:
            batch_size = self.batch_size

        embeddings = []

        total = len(texts)

        logger.info(
            "Embedding %d documents using %s",
            total,
            self._model,
        )

        for i in range(0, total, batch_size):

            batch = texts[i:i + batch_size]

            for text in batch:

                try:

                    response = genai.embed_content(
                        model=self._model,
                        content=text,
                    )

                except Exception as e:

                    logger.exception(e)
                    raise

                if isinstance(response, dict):

                    embeddings.append(
                        response["embedding"]
                    )

                else:

                    embeddings.append(
                        response.embedding
                    )

            if self.sleep_between_batches:
                time.sleep(self.sleep_between_batches)

        logger.info(
            "Generated %d embeddings.",
            len(embeddings),
        )

        return embeddings

    def embed_query(self, text):

        response = genai.embed_content(
            model=self._model,
            content=text,
        )

        if isinstance(response, dict):
            return response["embedding"]

        return response.embedding


# -------------------------------------------------------
# Build FAISS Index
# -------------------------------------------------------

def build_faq_vectorstore():

    if not os.path.exists(FAQ_FILE):
        raise FileNotFoundError(
            f"FAQ file not found: {FAQ_FILE}"
        )

    with open(
        FAQ_FILE,
        "r",
        encoding="utf-8",
    ) as f:

        faqs = json.load(f)

    questions = [
        item.get("question", "").strip()
        for item in faqs
    ]

    answers = [
        item.get("answer", "").strip()
        for item in faqs
    ]

    texts = [
        f"Q: {q}\nA: {a}"
        for q, a in zip(questions, answers)
    ]

    # Backup old index

    if os.path.exists(VECTORSTORE_DIR):

        backup_dir = (
            VECTORSTORE_DIR
            + ".old_"
            + time.strftime("%Y%m%d_%H%M%S")
        )

        logger.warning(
            "Existing vectorstore found. Moving to %s",
            backup_dir,
        )

        try:

            os.rename(
                VECTORSTORE_DIR,
                backup_dir,
            )

        except Exception:

            logger.warning(
                "Rename failed. Removing old index."
            )

            shutil.rmtree(
                VECTORSTORE_DIR,
                ignore_errors=True,
            )

    embeddings = GeminiEmbeddings()

    logger.info(
        "Generating embeddings using %s",
        EMBEDDING_MODEL,
    )

    vectors = embeddings.embed_documents(texts)

    if not vectors:
        raise RuntimeError(
            "No embeddings generated."
        )

    embedding_dim = len(vectors[0])

    logger.info(
        "Embedding dimension: %d",
        embedding_dim,
    )

    logger.info(
        "Building FAISS index..."
    )

    vectorstore = FAISS.from_texts(
        texts,
        embeddings,
    )

    os.makedirs(
        VECTORSTORE_DIR,
        exist_ok=True,
    )

    vectorstore.save_local(
        VECTORSTORE_DIR,
    )

    logger.info(
        "Saved vectorstore to %s",
        VECTORSTORE_DIR,
    )

    metadata = {
        "embedding_model": EMBEDDING_MODEL,
        "embedding_dim": embedding_dim,
    }

    with open(
        METADATA_PATH,
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            metadata,
            f,
            indent=2,
        )

    logger.info(
        "Metadata saved."
    )

    logger.info(
        "✅ FAISS index rebuilt successfully."
    )


if __name__ == "__main__":
    build_faq_vectorstore()