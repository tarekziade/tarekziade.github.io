---
layout: post
title: "Local AI: coding, completion, writing"
date: 2026-12-28
author: "Tarek Ziade"
tags: [Local AI, AI, Transformers, Neovim]
---

I want to be able by the end of 2027 to work fully with AI locally, without depending on a third party and paying for a subscription. The idea is:

> Local AI is about taking ownership of the tools that mediate my intellectual work.

I want from AI three things: coding, completion and writing. Here's how I am slowly getting there: first code completion in the editor, then a model that writes like me, then one model with adapters for everything. The goal is to do all my coding work with models that run locally. The first step is completion.

## Step one: completion in Neovim

I've started with fill-in-the-middle (FIM) completion. The model sees the code around the cursor and generates what should be inserted in the middle. This is a completion model (not a chat model), trained with the `fim_prefix`, `fim_suffix` and `fim_middle` tokens. Since the completion is short and the prompt is short, you can use a small model, which makes completion the easy first step to run locally.

In a nutshell, the setup is: Apple M5, 32 GB, everything stays local on 127.0.0.1. Neovim with ghost text, llm.nvim, the Rust language server llm-ls 0.5.3, and `llama-server` (llama.cpp with Metal) running the Mellum-4b-sft-all model (Apache-2.0, 4B params, Q8_0, 4.3 GB GGUF fully on GPU) from JetBrains. Since there is only one user, the server runs with one slot and no prompt store, because there will be one request at a time.

Here's the completion in Neovim:

![Neovim with llm.nvim completing code in the middle of a line](/assets/img/local-ai/neovim-fim-animation.svg)

One result: I ran my benchmark on my code, with a strict exact match on the rest of the line and it gives 22/40 in Python (transformers) and 16/25 in JavaScript. The fine-tune gains 7/40 in Python compared to the base model. The sample size is small, so a +/- 10 points range is a rough indication (from my slides) that is close to one standard error. 8 points for 22/40 and 10 points for 16/25. The 95% interval is wider: 40 to 69% for 22/40 and 45 to 80% for 16/25. I would not call it a coding assistant, but a typing accelerator because it only sees the code around the cursor.

One bug I've encountered: llm-ls 0.5.3 ships an outdated `tokenizers` that can't read Mellum's `tokenizer.json`. It would log an error and silently count bytes instead of tokens, so setting a token budget to "1,792" would mean a context size of ~600 tokens. Converting the file works around this (`setup/convert_tokenizer.py`).

See [the slides](https://tarekziade-local-fim-nvim.static.hf.space) and [the Space tarekziade/local-fim-nvim](https://huggingface.co/spaces/tarekziade/local-fim-nvim) for all the other details. The Space contains the whole setup.

## A model that writes like me

Now that completion works, I wanted to create a model that could turn my rough notes or plain drafts into blog entries in my voice.

I used the data of 348 posts, and roughly 160,000 words from my 2006-2012 archive and the posts I made later at [tarekziade/blog](https://github.com/tarekziade/blog) (2006-2020), without any duplication. 38 posts were not used: 32 were too short (less than 100 words), 5 were intentionally excluded because they cover the same topic as a test post, and 1 is almost entirely composed of tables. That leaves 280 posts (137,425 words), to be used for the training and validation sets, and 30 posts for the final test. Claude Sonnet transformed 765 passages of my posts into a rough note or a plain draft, and 715 pairs passed a script that verifies that numbers, links and names were kept. Out of the 280 posts, 256 generated the 665 training pairs, 18 generated the 50 validation passages and were not used for the training, and the last 6 did not generate any pairs. The validation passages and the final-test posts are independent sets.

Training: a LoRA adapter, rank 16, alpha 32, learning rate 1e-4, three passes in 75 minutes on four A10Gs. The second round first fixed the real English mistakes in the training texts (690 out of 715 passages). The second round is the model in use.

The fine-tuning was straightforward because I've been blogging for years, but what really surprised me was that the model already knew some of my public posts. I ran a recall test and found that when I included my name and example posts in the prompt, the base model would return original text runs up to 34 words that were not present in the draft. A control prompt without them returned much less. I saw the model reproduce parts of my old posts.

The result: A small logistic regression classifier that only uses function words, punctuation and rhythm, scores the voice of a text on a log-odds score where 0 means that it cannot tell my posts from other bloggers' and mine average +3.55. A vanilla Qwen4 gets -0.43, which is slightly on the side of the other bloggers, and the trained adapter gets around +1.75 to +2.17 depending on the setup. So the adapter gets closer to my voice, but not all the way. As a rough guide, +2.17 is about 9 to 1 in favor of me. The score measures style, not quality, and is not a calibrated probability. I judge that the text does not read as AI generated, but that's my own reading, not a measurement, since the only judge was Claude and the two AI detectors we tried missed most AI text. The meaning of the output still needs to be human-checked. Most serious changes of meaning come from bullet-note inputs.

This post is about not depending on a third party, so I want to say where Claude was still used. Claude also helped me build this whole setup, the plan, the scripts and the experiments. The model itself runs locally.

## Two models don't fit in 32 GB

Mellum and the writing model in [Strata](https://github.com/niko1221/strata) worked together, but the space was quite limited for anything else. I need space for other apps too.

I tried Strata to benefit from the expert offloading, but I decided not to use it for a good reason: Strata does not load an adapter, so you need to have a model merged for each adapter. The best 8-bit merged version maintained its voice score (+1.75) but the smaller one clearly lost some (+1.10), and having one merged version per adapter does not scale for several tasks.

My pivot was to use llama.cpp with the adapter not merged, and load it on the fly. Qwen4-35B (Unsloth UD-IQ3_XXS, 17.2 GB) works in llama.cpp if the writing adapter is converted to a GGUF LoRA file (44 MB). You can set the scale of the adapter in a request. 1 for writing, 0 for autocomplete. The voice score is +2.17 over 50 passages and 3 samples, with 33 tokens/s. It's faster than the merged version in Strata (22 to 24 tokens/s) but a different quantization.

When you have Mellum and the new Qwen4 setup loaded, you only have 8 to 12% of free memory.

The autocomplete fix is one of the findings I found the most useful for my readers, since it doesn't require any training. Qwen4 alone with the usual fill-in-the-middle prompt got 11 lines out of 160 exact. I changed the prompt in two ways: the typed part of the line is now located after the `fim_middle` marker, and the last partial word is regenerated with a grammar that enforces a match. This takes the score from 11 to 82 out of 160. Mellum gets 88 out of 160 for comparison. So you can do both tasks (writing and autocomplete) with one model.

The downsides are that if you ask for a completion while a passage is written, it will wait until the end (8.9 s in one test), and it will complete a single line only.

## From notes to a post

I've written the new `blog` command. I wrote this blog post with this command. It asks me questions one at a time, agrees on a plan for the sections with me, and then writes the blog post section by section, based on ordered notes. I've also added `/preview` and `/commit` commands. `/preview` will open the blog post in my browser, and `/commit` will commit the blog post along with its notes and images.

This is what the console looks like during the interview:

![The blog command in the pi console, asking questions one at a time](/assets/img/local-ai/interview.png)

The model doesn't really elaborate on its input, and if you ask for 400 words, it will make up an opinion, so I need to provide the length.

We are using two models, but it's the same Qwen4 loaded once in memory. The planner is a vanilla Qwen4, without the adapter and with a bit of thinking. It's the model that interviews me, agrees on a plan with me, writes the notes for each section and can read the whole blog post. The writer is the same Qwen4, but with my adapter activated and with thinking off. It only gets the notes for one section and turns them into my voice, because it was trained on single passages.

The drawback is that the writer doesn't know what the other sections say. If the notes repeat a fact, the blog post will repeat it. In this post, I ended up seeing the same sentence about checking the meaning three times. So now the planner has to make sure it provides each fact in a single section, and there's a small script that looks for sentences that say almost the same thing.

The pi configuration uses pi to drive everything, with an agents directory where the prompts are stored, offline, with thinking disabled for the writer. The system prompt that is used for writing (`write.md`) is short:

> You turn a plain draft or rough notes into a passage of Tarek Ziadé's blog, in his own voice. Keep every fact, name, number, link and opinion of the input and add none. Markers such as [CODE 1] and (L1) are copied exactly. Answer with the passage only.

The calls to the writer need to look like the training data, with reasoning effort disabled, a temperature of 0.7 and a `top_p` of 0.95. If you modify the prompt or activate thinking, the results will not be valid.

## What's next

In the long term I want to work with bigger models, which means offloading. The writing is also limited by the model size. I am using a 35B model for the planner, compressed to 17.2 GB so it can fit in my laptop, so it won't pick up on every repetition or contradiction. When it reviewed this blog post, it detected the repeating sentences, but missed two mistakes about the blog command. I still have to read the entire blog post myself.

I have been working on fixing offloading in Transformers itself for MoE models by streaming the experts directly from the SSD through a bounded slot-pool cache, where the routers in the next layers are guessing which experts should be prefetched. It's exposed via the `experts_offload` option in [the Transformers PR](https://github.com/huggingface/transformers/pull/50717).

I have [written a blog about it](https://huggingface.co/blog/moe-expert-streaming) where I am using Qwen3.8-Flash-Next with 121 GB of experts on my 32 GB Mac, and I am within 6% of Strata on token generation.

I am also looking into adding a `--adapter` option to `transformers serve` via [the PEFT draft](https://github.com/huggingface/transformers/pull/52460). The PR introduces a `--adapter name=path_or_repo` option in `transformers serve` to load one or several PEFT adapters on the model that is passed on the command line, and the model name of the request is used to decide which adapter will generate the answer. This makes it possible to have several adapters that share a single copy of the base model, one per task. It refuses to be used with `--continuous-batching` because the requests in a batch might need different adapters, and I haven't tested it with `--compile` or `--quantization`.

The idea is to have a single Qwen4 model in memory and a small adapter per task - writing, Python coding for the transformers project, maybe autocomplete - that will be selected on each request. I haven't started to code the coding adapter.

The next step is to start coding with Qwen and see how it goes. I am also looking into fine-tuning a model to work with transformers, but it's hard.

## How people will take it

I am not really doubting the technique, but I wonder how people will take it when they know that I am extending my notes to full writings with the model. People tend to get upset about this. This is disclosed, posts that are written with the model are still AI-assisted. The note at the bottom of the blog says "Some of the content may be generated by AI", but for this post I want to make it clearer: this post was written from my notes using a local model on my laptop.

---

Generated by a model trained on my writing style, from my [notes](https://github.com/tarekziade/tarekziade.github.io/blob/main/_notes/2026-12-28-local-ai-coding-completion-writing.md)
