"""Actual tiny Hugging Face BERT + SentenceTransformer + FAISS retrieval.

Train local random-weight encoder from synthetic query/document pairs only.
This is an educational model, NOT pretrained semantic quality or a
download of customer data. Temporary model/tokenizer files are never committed.
"""
from __future__ import annotations

import json
import tempfile
import numpy as np
import torch
from torch import nn
from tokenizers import Tokenizer, models as tokmodels, trainers, pre_tokenizers, processors
from transformers import BertConfig, BertModel, PreTrainedTokenizerFast
from sentence_transformers import SentenceTransformer
from sentence_transformers.sentence_transformer.modules import Transformer, Pooling
import faiss
from projects.generative_ai.corpus import build_corpus, eligible, cases, TRAIN_FAMILIES, TEST_FAMILIES
from projects.generative_ai.retrieval import rank_metrics


def train_tokenizer(texts):
    """Byte-level BPE learns reusable subwords from train text, not held-out labels."""
    tokenizer=Tokenizer(tokmodels.BPE(unk_token="[UNK]"))
    tokenizer.pre_tokenizer=pre_tokenizers.ByteLevel(add_prefix_space=False)
    specials=["[PAD]","[UNK]","[CLS]","[SEP]","[MASK]"]
    tokenizer.train_from_iterator(texts,trainer=trainers.BpeTrainer(
        vocab_size=380,special_tokens=specials,initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
    tokenizer.post_processor=processors.TemplateProcessing(
        single="[CLS] $A [SEP]",pair="[CLS] $A [SEP] $B:1 [SEP]:1",
        special_tokens=[("[CLS]",tokenizer.token_to_id("[CLS]")),("[SEP]",tokenizer.token_to_id("[SEP]"))])
    return PreTrainedTokenizerFast(tokenizer_object=tokenizer,pad_token="[PAD]",unk_token="[UNK]",
                                   cls_token="[CLS]",sep_token="[SEP]",mask_token="[MASK]",model_max_length=128)


def normalized_encode(model,texts):
    features=model.tokenize(texts)
    # Actual SentenceTransformer pooling then cosine-normalization.
    embeddings=model(features)["sentence_embedding"]
    return nn.functional.normalize(embeddings,dim=1)


def run(steps=120):
    if type(steps)!=int or steps<1:
        raise ValueError("Positive training steps required")
    torch.manual_seed(42); torch.set_num_threads(2)
    rng=np.random.default_rng(42)
    docs=build_corpus()
    train=[d for d in docs if d.family in TRAIN_FAMILIES and d.doc_id.endswith("-v2") and d.approved]
    training=cases(TRAIN_FAMILIES,test=False)
    # Build a synthetic, shared/public-style training dataset. In production
    # cross-tenant training requires explicit authorization; no real tenant data.
    by_id={d.doc_id:d for d in train}
    queries=[q for _,q,_ in training]
    tokenizer=train_tokenizer([d.text for d in train]+queries)
    with tempfile.TemporaryDirectory(prefix="handbook-encoder-") as tmp:
        tokenizer.save_pretrained(tmp)
        bert=BertModel(BertConfig(vocab_size=len(tokenizer),hidden_size=48,num_hidden_layers=2,
                                  num_attention_heads=4,intermediate_size=96,max_position_embeddings=128,
                                  pad_token_id=tokenizer.pad_token_id))
        bert.save_pretrained(tmp)
        encoder=Transformer(tmp,model_kwargs={"local_files_only":True},
                            processor_kwargs={"local_files_only":True},max_seq_length=128)
        pool=Pooling(48,pooling_mode="mean")
        model=SentenceTransformer(modules=[encoder,pool],device="cpu")
        # Same authorizations at evaluation; no global nearest neighbor search.
        holdout=cases(TEST_FAMILIES,test=True)
        def evaluate():
            model.eval(); ranks=[]; errors=[]
            with torch.no_grad():
                indexes={}
                for principal in {p for p,_,_ in holdout}:
                    scope=eligible(docs,principal)
                    vectors=normalized_encode(model,[d.text for d in scope]).detach().numpy().astype("float32")
                    # Inner product equals cosine after unit normalization.
                    idx=faiss.IndexFlatIP(vectors.shape[1]); idx.add(np.ascontiguousarray(vectors))
                    indexes[principal]=(idx,scope)
                for p,q,gold in holdout:
                    idx,scope=indexes[p]
                    vector=normalized_encode(model,[q]).detach().numpy().astype("float32")
                    scores,ids=idx.search(vector,min(5,len(scope)))
                    ranked=[scope[i].doc_id for i in ids[0] if i>=0]
                    ranks.append(ranked.index(gold)+1 if gold in ranked else 0)
                    errors.extend(doc_id for doc_id in ranked if doc_id not in {d.doc_id for d in scope})
            return rank_metrics(ranks)|{"unauthorized_candidates":len(errors)}
        initial=evaluate()
        opt=torch.optim.AdamW(model.parameters(),lr=.002)
        trace=[]
        # Multiple-negatives batch. Avoid duplicate gold docs in the batch so
        # one true match is not treated as a negative for another query.
        groups={}
        for _,q,gold in training:
            groups.setdefault(gold,[]).append(q)
        keys=sorted(groups)
        for step in range(steps):
            model.train()
            # Tenant-independent text queries may genuinely match both tenants.
            # Group batch by one tenant so opposite-tenant identical queries
            # do not become false-negative collisions. Choose distinct records.
            tenant="north_demo" if step%2==0 else "south_demo"
            candidate=[k for k in keys if k.startswith(tenant+"-")]
            chosen=rng.choice(candidate,size=min(16,len(candidate)),replace=False)
            query=[str(rng.choice(groups[k])) for k in chosen]
            positive=[by_id[k].text for k in chosen]
            q=normalized_encode(model,query); d=normalized_encode(model,positive)
            logits=q@d.T/.07
            targets=torch.arange(len(chosen))
            loss=(nn.functional.cross_entropy(logits,targets)+nn.functional.cross_entropy(logits.T,targets))/2
            opt.zero_grad(); loss.backward(); opt.step()
            if step in (0,steps-1) or (step+1)%30==0:
                trace.append({"step":step+1,"training_loss":float(loss.detach())})
        final=evaluate()
    return {"synthetic":True,"seed":42,"training_queries":len(training),
            "train_documents":len(train),"steps":steps,"dimension":48,"tokenizer_vocab":len(tokenizer),
            "train_families":list(TRAIN_FAMILIES),"test_families":list(TEST_FAMILIES),
            "untrained_bert_faiss":initial,"trained_bert_faiss":final,"loss_trace":trace,
            "model_weights_committed":False}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
