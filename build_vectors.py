"""
Build the tool vector index. Run at image build time so containers start ready
(the free tier has no persistent disk, and a cold build on every boot would add
minutes to the first request).

  python build_vectors.py [--db sqlite:///path.db]

The embedding model is local (model2vec static embeddings), so no API key is
needed here. Set TOOL_EMBEDDINGS=hosted + QWEN_BASE_URL/QWEN_API_KEY to use an
OpenAI-compatible endpoint instead.
"""
import argparse
import os
import sys
import time


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", help="SQLALCHEMY_DATABASE_URI to read tools from")
    args = ap.parse_args()

    if args.db:
        os.environ["DATABASE_URL"] = args.db
    os.environ.setdefault("SECRET_KEY", "vector-build-only")

    from app import app  # noqa: E402
    import retrieval  # noqa: E402

    with app.app_context():
        started = time.time()
        ok = retrieval.build()
        print(
            f"vectors: {'built' if ok else 'FAILED'} in {time.time() - started:.1f}s "
            f"| provider={retrieval.provider()} | file={retrieval.vectors_path()}"
        )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
