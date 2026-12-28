"""BM25, latent semantic embeddings, reciprocal rank fusion, reranking.

The teaching corpus is scoped before ANY feature statistics or scoring.
LSA is classical text embedding, not a learned transformer. The optional
dense_encoder lab implements actual tiny sentence embeddings + FAISS.
"""
from __future__ import annotations

from collections import Counter
import math
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from sklearn.linear_model import LogisticRegression
from projects.generative_ai.corpus import eligible, build_corpus, cases, TRAIN_FAMILIES, TEST_FAMILIES, AS_OF


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class ScopedIndex:
    """Recompute from an authorized snapshot (toy scale, no global cache)."""

    def __init__(self, docs, principal, as_of=AS_OF):
        self.docs = eligible(docs, principal, as_of)
        self.tokens = [tokenize(d.text) for d in self.docs]
        self.counts = [Counter(t) for t in self.tokens]
        self.df = Counter(word for counts in self.counts for word in counts)
        self.avg_len = np.mean([len(t) for t in self.tokens]) if self.tokens else 1.0
        # Char n-grams tolerate different inflections/codes. Fit only authorized
        # documents; no unseen tenant document changes IDF or projection.
        self.vectorizer = None
        if self.docs:
            self.vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3,5), min_df=1)
            matrix = self.vectorizer.fit_transform([d.text for d in self.docs])
            dims = min(24, matrix.shape[0]-1, matrix.shape[1]-1)
            self.svd = TruncatedSVD(n_components=dims, random_state=42) if dims>=2 else None
            self.vectors = (normalize(self.svd.fit_transform(matrix))
                            if self.svd is not None else matrix.toarray())

    def bm25(self, query, k1=1.5, b=.75):
        """Positive IDF Robertson-style BM25; scores not probabilities."""
        counts = Counter(tokenize(query))
        scores = np.zeros(len(self.docs))
        for term, frequency in counts.items():
            n = self.df.get(term,0)
            if not n:
                continue
            idf = math.log(1+(len(self.docs)-n+.5)/(n+.5))
            for i, doc in enumerate(self.counts):
                tf = doc.get(term,0)
                norm = k1*(1-b+b*len(self.tokens[i])/self.avg_len)
                scores[i] += frequency*idf*tf*(k1+1)/(tf+norm)
        return scores

    def semantic(self, query):
        if not self.docs:
            return np.zeros(0)
        q = self.vectorizer.transform([query])
        q = normalize(self.svd.transform(q)) if self.svd is not None else q.toarray()
        return self.vectors @ q[0]

    def order(self, scores):
        """Stable tie-break by opaque ID. Reject NaN and invalid dimensions."""
        scores = np.asarray(scores)
        if scores.shape != (len(self.docs),) or not np.isfinite(scores).all():
            raise ValueError("Invalid score vector")
        return sorted(range(len(scores)),key=lambda i:(-scores[i],self.docs[i].doc_id))

    def pair_features(self, query):
        bm = self.bm25(query)
        sem = self.semantic(query)
        q = set(tokenize(query))
        overlap = np.array([len(q.intersection(t))/max(1,len(q)) for t in self.tokens])
        # Pair features only; no gold asset/field labels, no tenant ID.
        return np.column_stack((bm,sem,overlap)) if self.docs else np.empty((0,3))

    def rank(self, query, method="hybrid", *, reranker=None, k=5):
        if type(k) != int or not 1 <= k <= 100 or not isinstance(query,str) or not query.strip() or len(query)>500:
            raise ValueError("Invalid retrieval request")
        if method not in {"bm25","lsa","hybrid","rerank"}:
            raise ValueError("Unknown ranker")
        features = self.pair_features(query)
        bm,sem = features[:,0],features[:,1]
        if method == "bm25":
            scores = bm
        elif method == "lsa":
            scores = sem
        else:
            # RRF uses ranks (not incompatible raw BM25/cosine scales).
            scores = np.zeros(len(bm))
            for row in (bm,sem):
                for rank,i in enumerate(self.order(row),1):
                    scores[i] += 1/(60+rank)
            if method=="rerank":
                if reranker is None:
                    raise ValueError("Reranker not fitted")
                # Candidate generation first, then pairwise logistic scores.
                candidates = self.order(scores)[:10]
                values = np.full(len(scores),-1.)
                if candidates:
                    values[candidates] = reranker.predict_proba(features[candidates])[:,1]
                scores = values
        return [(self.docs[i],float(scores[i])) for i in self.order(scores)[:k]]


def train_reranker(docs):
    """Supervised pair reranker. Fit ONLY on train-family query labels.

    Training negatives come from the eight training families only; holdout
    family text is available for retrieval but NOT labeled pairs for fit.
    """
    train_docs = [doc for doc in docs if doc.family in TRAIN_FAMILIES]
    X, y = [], []
    training_cases = cases(TRAIN_FAMILIES,test=False)
    scopes = {p:ScopedIndex(train_docs,p) for p in {p for p,_,_ in training_cases}}
    for principal, query, gold in training_cases:
        scope = scopes[principal]
        features = scope.pair_features(query)
        X.extend(features.tolist())
        y.extend(int(d.doc_id==gold) for d in scope.docs)
    model = LogisticRegression(max_iter=250,class_weight="balanced",random_state=42)
    model.fit(X,y)
    return model,dict(training_pairs=len(y),positive_pairs=sum(y),training_queries=len(cases(TRAIN_FAMILIES,test=False)))


def rank_metrics(ranks):
    if not ranks:
        raise ValueError("No evaluation queries")
    return {f"recall_at_{k}":float(np.mean([0<r<=k for r in ranks])) for k in (1,3,5)} | {
        "mrr_at_5":float(np.mean([1/r if 0<r<=5 else 0 for r in ranks])),
        "queries":len(ranks)
    }


def run():
    docs = build_corpus()
    model, info = train_reranker(docs)
    holdout = cases(TEST_FAMILIES,test=True)
    outputs={}
    # Same authorized scope reused within the evaluation for identical trusted principal.
    scopes = {p:ScopedIndex(docs,p) for p in {p for p,_,_ in holdout}}
    for method in ("bm25","lsa","hybrid","rerank"):
        ranks=[]
        for principal,query,gold in holdout:
            ranking=[d.doc_id for d,_ in scopes[principal].rank(query,method,reranker=model)]
            ranks.append(ranking.index(gold)+1 if gold in ranking else 0)
        outputs[method]=rank_metrics(ranks)
    return {"synthetic":True,"documents":len(docs),"train_families":list(TRAIN_FAMILIES),
            "test_families":list(TEST_FAMILIES),**info,"metrics":outputs}


if __name__ == "__main__":
    import json
    print(json.dumps(run(),indent=2,allow_nan=False))
