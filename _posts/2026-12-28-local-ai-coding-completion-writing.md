---
layout: post
title: "Local AI: coding, completion, writing"
date: 2026-12-28
author: "Tarek Ziade"
tags: [Local AI, AI, Transformers, Neovim]
---

![Local AI on a MacBook M5: Neovim and the blog command share one Qwen4 model in llama-server, used for completion, planning and, with the writing adapter on, for writing](/assets/img/local-ai/local-ai-architecture.svg)

I want to be able by the end of 2027 to work fully with AI locally, without depending on a third party and paying for a subscription. The idea is:

> Local AI is about taking ownership of the tools that mediate my intellectual work.

I want from AI three things: coding, completion and writing. Here's how I am slowly getting there: first code completion in the editor, then a model that writes like me, then one model with adapters for everything. The goal is to do all my coding work with models that run locally. The first step is completion.

## Step one: completion in Neovim

I've started with fill-in-the-middle (FIM) completion. The model sees the code around the cursor and generates what should be inserted in the middle. This is a completion model (not a chat model), trained with the `fim_prefix`, `fim_suffix` and `fim_middle` tokens. Since the completion is short and the prompt is short, you can use a small model, which makes completion the easy first step to run locally.

In a nutshell, the setup is my MacBook with an Apple M5 and 32 GB, and everything stays local. Neovim displays the completion as ghost text with llm.nvim and the llm-ls language server, and `llama-server` (llama.cpp) runs Mellum-4b, a small completion model from JetBrains.

Here's the completion in Neovim:

![Neovim with llm.nvim completing code in the middle of a line](/assets/img/local-ai/neovim-fim-animation.svg)

One result: I ran my benchmark on my code, with a strict exact match on the rest of the line and it gives 22/40 in Python (transformers) and 16/25 in JavaScript. The sample size is small, so take this as a rough indication. I would not call it a coding assistant, but a typing accelerator because it only sees the code around the cursor.

One bug I've encountered: llm-ls ships an outdated `tokenizers` that can't read Mellum's `tokenizer.json`. It would log an error and silently count bytes instead of tokens, so the model was getting much less context than what I had asked for. Converting the file works around this.

See [the slides](https://tarekziade-local-fim-nvim.static.hf.space) and [the Space tarekziade/local-fim-nvim](https://huggingface.co/spaces/tarekziade/local-fim-nvim) for all the other details. The Space contains the whole setup.

## A model that writes like me

Now that completion works, I wanted to create a model that could turn my rough notes or plain drafts into blog entries in my voice.

I used 280 posts from my 2006-2012 archive and from [tarekziade/blog](https://github.com/tarekziade/blog) (2006-2020), and kept 30 others for the final test. Claude Sonnet transformed passages of my posts into rough notes or plain drafts, and a script verified that numbers, links and names were kept. The model then learned to go from the notes back to my text, as a LoRA adapter on top of Qwen4.

The fine-tuning was straightforward because I've been blogging for years, but what really surprised me was that the model already knew some of my public posts. When I included my name and example posts in the prompt, the base model would return pieces of my original text, up to 34 words in a row, that were not present in the draft.

The result: I used a small classifier that separates my old posts from other bloggers' posts by looking at function words, punctuation and rhythm. It places the trained adapter much closer to me than a vanilla Qwen4, but not all the way. It measures style, not quality. I judge that the text does not read as AI generated, but that's my own reading, not a measurement, since the only judge was Claude and the two AI detectors we tried missed most AI text. The meaning of the output still needs to be human-checked. Most serious changes of meaning come from bullet-note inputs.

This post is about not depending on a third party, so I want to say where Claude was still used. Claude also helped me build this whole setup, the plan, the scripts and the experiments. The model itself runs locally.

## Two models don't fit in 32 GB

Mellum and the writing model in [Strata](https://github.com/niko1221/strata) worked together, but the space was quite limited for anything else. I need space for other apps too.

I tried Strata to benefit from the expert offloading, but I decided not to use it for a good reason: Strata does not load an adapter, so you need to have a model merged for each adapter. That does not scale for several tasks.

My pivot was to use llama.cpp with the adapter not merged, and load it on the fly. Qwen4-35B is compressed to 17.2 GB, and the writing adapter adds only 44 MB. You can set the scale of the adapter in a request. 1 for writing, 0 for autocomplete. It writes at 33 tokens/s.

When you have Mellum and the new Qwen4 setup loaded, you only have 8 to 12% of free memory.

The autocomplete fix is one of the findings I found the most useful for my readers, since it doesn't require any training. Qwen4 alone with the usual fill-in-the-middle prompt got 11 lines out of 160 exact. I changed the prompt in two ways: the typed part of the line is now located after the `fim_middle` marker, and the last partial word is regenerated with a grammar that enforces a match. This takes the score from 11 to 82 out of 160. Mellum gets 88 out of 160 for comparison. So you can do both tasks (writing and autocomplete) with one model.

The downsides are that if you ask for a completion while a passage is written, it will wait until the end, and it will complete a single line only.

## From notes to a post

I've written the new `blog` command. I wrote this blog post with this command. It asks me questions one at a time, agrees on a plan for the sections with me, and then writes the blog post section by section, based on ordered notes. I've also added `/preview` and `/commit` commands. `/preview` will open the blog post in my browser, and `/commit` will commit the blog post along with its notes and images.

This is what the console looks like during the interview:

![The blog command in the pi console, asking questions one at a time](/assets/img/local-ai/interview.png)

The model doesn't really elaborate on its input, and if you ask for 400 words, it will make up an opinion, so I need to provide the length.

We are using two models, but it's the same Qwen4 loaded once in memory. The planner is a vanilla Qwen4, without the adapter and with a bit of thinking. It's the model that interviews me, agrees on a plan with me, writes the notes for each section and can read the whole blog post. The writer is the same Qwen4, but with my adapter activated and with thinking off. It only gets the notes for one section and turns them into my voice, because it was trained on single passages.

The drawback is that the writer doesn't know what the other sections say. If the notes repeat a fact, the blog post will repeat it. In this post, I ended up seeing the same sentence about checking the meaning three times. So now the planner has to make sure it provides each fact in a single section, and there's a small script that looks for sentences that say almost the same thing.

The pi configuration uses pi to drive everything, with an agents directory where the prompts are stored, offline, with thinking disabled for the writer. The system prompt that is used for writing (`write.md`) is short:

> You turn a plain draft or rough notes into a passage of Tarek Ziadé's blog, in his own voice. Keep every fact, name, number, link and opinion of the input and add none. Markers such as [CODE 1] and (L1) are copied exactly. Answer with the passage only.

The calls to the writer need to look like the training data, with the same prompt and thinking disabled. If you modify the prompt or activate thinking, the results will not be valid.

## What's next

In the long term I want to work with bigger models, which means offloading. The writing is also limited by the model size. I am using a 35B model for the planner, compressed so it can fit in my laptop, so it won't pick up on every repetition or contradiction. When it reviewed this blog post, it detected the repeating sentences, but missed two mistakes about the blog command. I still have to read the entire blog post myself.

I have been working on fixing offloading in Transformers itself for MoE models by streaming the experts directly from the SSD. It's exposed via the `experts_offload` option in [the Transformers PR](https://github.com/huggingface/transformers/pull/50717).

I have [written a blog about it](https://huggingface.co/blog/moe-expert-streaming) where I am running a model with 121 GB of experts on my 32 GB Mac.

I am also looking into adding a `--adapter` option to `transformers serve` via [the PEFT draft](https://github.com/huggingface/transformers/pull/52460). This makes it possible to have several adapters that share a single copy of the base model, one per task, and each request picks the one it needs. It's still a draft.

The idea is to have a single Qwen4 model in memory and a small adapter per task - writing, Python coding for the transformers project, maybe autocomplete - that will be selected on each request. I haven't started to code the coding adapter.

The next step is to start coding with Qwen and see how it goes. I am also looking into fine-tuning a model to work with transformers, but it's hard.

## How people will take it

I am not really doubting the technique, but I wonder how people will take it when they know that I am extending my notes to full writings with the model. People tend to get upset about this. This is disclosed, posts that are written with the model are still AI-assisted. The note at the bottom of the blog says "Some of the content may be generated by AI", but for this post I want to make it clearer: this post was written from my notes using a local model on my laptop.

---

Generated by a model trained on my writing style, from my [notes](https://github.com/tarekziade/tarekziade.github.io/blob/main/_notes/2026-12-28-local-ai-coding-completion-writing.md)
