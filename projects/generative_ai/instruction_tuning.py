"""Tiny causal LM from random config; actual Hugging Face + PEFT LoRA.

This is local synthetic extraction, not pretrained Llama quality. Train on
combinations of fictional values; held-out combinations are disjoint.
No weights, access tokens, model downloads or cloud calls.
"""
from __future__ import annotations

from copy import deepcopy
import json
import itertools
import numpy as np
import torch
from torch import nn
from tokenizers import Tokenizer, models, pre_tokenizers
from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast
from peft import LoraConfig,get_peft_model

VALUES=tuple(f"value{i}" for i in range(12))
SPECIAL=["[PAD]","[UNK]","[BOS]","[EOS]"]
WORDS=SPECIAL+["record","queue","tag","question","answer",";"]+list(VALUES)


def tokenizer():
    # Vocabulary defined independently as the synthetic domain schema, not
    # fitted on held-out examples. Open vocabulary models use subwords.
    tok=Tokenizer(models.WordLevel({word:i for i,word in enumerate(WORDS)},unk_token="[UNK]"))
    tok.pre_tokenizer=pre_tokenizers.WhitespaceSplit()
    return PreTrainedTokenizerFast(tokenizer_object=tok,pad_token="[PAD]",unk_token="[UNK]",
                                   bos_token="[BOS]",eos_token="[EOS]")


def data():
    train=[]; test=[]
    for i,j in itertools.product(range(len(VALUES)),repeat=2):
        if i==j:
            continue
        # Held-out PAIR, not random duplicate prompt variants.
        rows=test if (i+2*j)%5==0 else train
        for field in ("queue","tag"):
            for reversed_order in (False,True):
                source=(f"tag {VALUES[j]} ; queue {VALUES[i]}" if reversed_order
                        else f"queue {VALUES[i]} ; tag {VALUES[j]}")
                prompt=f"[BOS] record {source} ; question {field} answer"
                rows.append((prompt,VALUES[i] if field=="queue" else VALUES[j],(i,j)))
    return train,test


def create_model(tok):
    config=LlamaConfig(vocab_size=len(tok),hidden_size=48,intermediate_size=96,num_hidden_layers=2,
                       num_attention_heads=4,num_key_value_heads=2,max_position_embeddings=64,
                       pad_token_id=tok.pad_token_id,bos_token_id=tok.bos_token_id,
                       eos_token_id=tok.eos_token_id,tie_word_embeddings=False,use_cache=False)
    return LlamaForCausalLM(config)


def batch(tok,examples,indices,*,pretrain=False):
    rows=[]; labels=[]
    for idx in indices:
        prompt,value,_=examples[idx]
        if pretrain:
            # Domain LM on source records ONLY, no answer tokens or questions.
            text=prompt.split(" ; question")[0]+" [EOS]"
            ids=tok.encode(text,add_special_tokens=False)
            label=list(ids)
        else:
            context=tok.encode(prompt,add_special_tokens=False)
            ids=context+tok.encode(value+" [EOS]",add_special_tokens=False)
            # Crucial: supervised instruction-tuning loss is on answer/EOS,
            # not the prompt. Causal LM shifts labels internally.
            label=[-100]*len(context)+ids[len(context):]
        rows.append(ids); labels.append(label)
    return torch.tensor(rows,dtype=torch.long),torch.tensor(labels,dtype=torch.long)


def train(model,tok,examples,steps,seed,lr,*,pretrain=False):
    rng=np.random.default_rng(seed)
    optimizer=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=lr)
    model.train(); logs=[]
    for step in range(steps):
        indices=rng.choice(len(examples),size=min(32,len(examples)),replace=False)
        x,y=batch(tok,examples,indices,pretrain=pretrain)
        loss=model(input_ids=x,attention_mask=torch.ones_like(x),labels=y,use_cache=False).loss
        if not torch.isfinite(loss): raise RuntimeError("Nonfinite training loss")
        optimizer.zero_grad(); loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(),1.)
        optimizer.step()
        if step in (0,steps-1) or (step+1)%50==0:
            logs.append({"step":step+1,"train_loss":float(loss.detach())})
    return logs


def extract_source(prompt):
    """Parse the fixed record grammar, independently of held-out answer labels."""
    tokens=prompt.split()
    if (len(tokens)!=11 or tokens[:2]!=["[BOS]","record"] or
            tokens[4]!=";" or tokens[7:9]!=[";","question"] or
            tokens[-1]!="answer"):
        return None
    fields={tokens[2]:tokens[3],tokens[5]:tokens[6]}
    if set(fields)!={"queue","tag"} or not set(fields.values())<=set(VALUES):
        return None
    return fields.get(tokens[9])


def evaluate(model,tok,examples):
    model.eval(); value_correct=sequence_correct=valid_supported=invalid=unsupported=0
    # Greedy two-token generation via actual Transformers generate API.
    with torch.no_grad():
        for i in range(0,len(examples),32):
            part=examples[i:i+32]
            prompts=[tok.encode(p,add_special_tokens=False) for p,_,_ in part]
            x=torch.tensor(prompts)
            generated=model.generate(input_ids=x,attention_mask=torch.ones_like(x),max_new_tokens=2,
                                     do_sample=False,pad_token_id=tok.pad_token_id,
                                     eos_token_id=tok.eos_token_id,use_cache=False)
            for tokens,(prompt,expected,_) in zip(generated[:,x.shape[1]:].tolist(),part):
                wanted=tok.convert_tokens_to_ids(expected)
                value_correct+=int(bool(tokens) and tokens[0]==wanted)
                exact=tokens==[wanted,tok.eos_token_id]
                sequence_correct+=int(exact)
                # An application can deterministically compare exact source value
                # and shape; abstain rather than releasing an unsupported answer.
                source_value=extract_source(prompt)
                supported=(source_value is not None and
                           tokens==[tok.convert_tokens_to_ids(source_value),tok.eos_token_id])
                valid_supported+=int(supported); invalid+=int(not supported); unsupported+=int(supported and not exact)
    n=len(examples)
    total=sum(p.numel() for p in model.parameters())
    trainable=sum(p.numel() for p in model.parameters() if p.requires_grad)
    return {"queries":n,"first_value_accuracy":value_correct/n,"exact_value_eos_accuracy":sequence_correct/n,
            "verified_answers":valid_supported,"abstained_by_exact_gate":invalid,
            "unsupported_released":unsupported,"parameter_count":total,"trainable_count":trainable}


def run(base_steps=40,sft_steps=200):
    if min(base_steps,sft_steps)<1: raise ValueError("Training steps must be positive")
    torch.manual_seed(42); torch.set_num_threads(2)
    tok=tokenizer()
    training,holdout=data()
    assert not {p for _,_,p in training}&{p for _,_,p in holdout}
    base=create_model(tok)
    base_logs=train(base,tok,training,base_steps,42,.003,pretrain=True)
    baseline=evaluate(base,tok,holdout)
    full=deepcopy(base)
    logs_full=train(full,tok,training,sft_steps,43,.003)
    result_full=evaluate(full,tok,holdout)
    adapter=get_peft_model(deepcopy(base),LoraConfig(r=4,lora_alpha=8,lora_dropout=0.,
        target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"],
        task_type="CAUSAL_LM",bias="none"))
    logs_adapter=train(adapter,tok,training,sft_steps,43,.006)
    result_adapter=evaluate(adapter,tok,holdout)
    # Actual PEFT merge/unload vs adapter greedy exact agreement on holdout.
    first=holdout[:16]
    x=torch.tensor([tok.encode(p,add_special_tokens=False) for p,_,_ in first])
    adapter.eval()
    with torch.no_grad():
        before=adapter(input_ids=x,attention_mask=torch.ones_like(x),use_cache=False).logits
    merged=adapter.merge_and_unload(); merged.eval()
    with torch.no_grad():
        after=merged(input_ids=x,attention_mask=torch.ones_like(x),use_cache=False).logits
    delta=float((before-after).abs().max())
    if not torch.allclose(before,after,rtol=1e-4,atol=1e-4):
        raise RuntimeError("LoRA merge logits not equivalent within tolerance")
    return {"synthetic":True,"seed":42,"training_prompts":len(training),"test_prompts":len(holdout),
            "train_combinations":len({p for _,_,p in training}),"test_combinations":len({p for _,_,p in holdout}),
            "base_steps":base_steps,"sft_steps":sft_steps,"base_lm":baseline,
            "full_sft":result_full,"lora_sft":result_adapter,"extractive_baseline_accuracy":sum(extract_source(p)==v for p,v,_ in holdout)/len(holdout),
            "merged_lora_max_absolute_logit_difference":delta,
            "training_loss":{"base":base_logs,"full":logs_full,"lora":logs_adapter},
            "note":"random-config tiny Llama architecture; no downloaded pretrained weights; exact gate is domain-specific"}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
