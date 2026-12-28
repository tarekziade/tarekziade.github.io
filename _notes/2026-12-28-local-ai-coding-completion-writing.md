# Raw notes: Local AI: coding, completion, writing

By the end of 2027, I want to fully work with AI locally, without depending on a third-party and paying for a subscription. The idea behind it, in one line:

> Local AI is about taking ownership of the tools that mediate my intellectual work.

What I need from AI is three things: coding, completion and writing. This post tells how I am gradually getting there: first code completion in the editor, then a model that writes like me, and finally one model with adapters for everything. The goal: do all my coding with models that run locally; completion is step one.

## Step one: completion in Neovim

I started with fill-in-the-middle (FIM) completion: the model sees the code before and after the cursor and writes what should go in between. It uses a completion model, not a chat model, trained with the `fim_prefix`, `fim_suffix` and `fim_middle` tokens. The output is short and the prompt is short, so a small model is enough, which is why completion is the easy first step to run locally.

The setup, in a nutshell: Apple M5, 32 GB, nothing leaves 127.0.0.1. Neovim with ghost text, llm.nvim, the Rust language server llm-ls 0.5.3, and `llama-server` (llama.cpp with Metal) running the model Mellum-4b-sft-all from JetBrains, Apache-2.0, 4B params, Q8_0, 4.3 GB GGUF fully on GPU. One user means one request at a time, so one slot and no prompt store.

Here is the completion at work in Neovim:

![Neovim with llm.nvim completing code in the middle of a line](/assets/img/local-ai/neovim-fim-animation.svg)

One result: I ran my benchmark on my own code, with a strict exact rest of line, and it gives Python (transformers) 22/40 and JavaScript 16/25, and the fine-tune gains 7/40 on Python over the base model. The samples are small, so the plus or minus 10 points is a rough indication from my slides, close to one standard error: 8 points for 22/40 and 10 points for 16/25. A 95% interval is wider: 40 to 69% for 22/40, and 45 to 80% for 16/25. I wouldn't call it a coding assistant, but a typing accelerator: it only sees the code around the cursor.

One bug I encountered: llm-ls 0.5.3 bundles an old `tokenizers` that cannot read Mellum's `tokenizer.json`. It logged an error and silently counted bytes instead of tokens, so a budget set to "1,792" meant about 600 tokens of context. Converting the file fixes it (`setup/convert_tokenizer.py`).

For all the other details, go to [the slides](https://tarekziade-local-fim-nvim.static.hf.space) and [the Space tarekziade/local-fim-nvim](https://huggingface.co/spaces/tarekziade/local-fim-nvim), which contains the whole setup.

## A model that writes like me

Now that completion works, I wanted to create a model that would transform my rough notes or plain drafts into blog entries in my voice.

I used the data of 348 posts, and roughly 160,000 words from my 2006-2012 archive and the posts I made later at [tarekziade/blog](https://github.com/tarekziade/blog) (2006-2020), without any duplication. 38 posts were not used: 32 were too short (less than 100 words), 5 were intentionally excluded because they cover the same topic as a test post, and 1 is almost entirely composed of tables. That leaves 280 posts (137,425 words), to be used for the training and validation sets, and 30 posts for the final test. Claude Sonnet transformed 765 passages of my posts into a rough note or a plain draft, and 715 pairs passed a script that verifies that numbers, links and names were kept. Out of the 280 posts, 256 generated the 665 training pairs, 18 generated the 50 validation passages and were not used for the training, and the last 6 did not generate any pairs. The validation passages and the final-test posts are independent sets.

Training: a LoRA adapter, rank 16, alpha 32, learning rate 1e-4, three passes in 75 minutes on four A10Gs. The second round first fixed the real English mistakes in the training texts (690 out of 715 passages). The second round is the model in use.

The fine-tuning was straightforward because I've been blogging for years, but what really surprised me was that the model already knew some of my public posts. I ran a recall test and found that when I included my name and example posts in the prompt, the base model would return original text runs up to 34 words that were not present in the draft. A control prompt without them returned much less. I saw the model reproduce parts of my old posts.

The result: A small logistic regression classifier that only uses function words, punctuation and rhythm, scores the voice of a text on a log-odds score where 0 means that it cannot tell my posts from other bloggers' and mine average +3.55. A vanilla Qwen4 gets -0.43, which is slightly on the side of the other bloggers, and the trained adapter gets around +1.75 to +2.17 depending on the setup. So the adapter gets closer to my voice, but not all the way. As a rough guide, +2.17 is about 9 to 1 in favor of me. The score measures style, not quality, and is not a calibrated probability. I judge that the text does not read as AI generated, but that's my own reading, not a measurement, since the only judge was Claude and the two AI detectors we tried missed most AI text. The meaning of the output still needs to be human-checked. Most serious changes of meaning come from bullet-note inputs.

This post is about not depending on a third party, so I want to say where Claude was still used. Claude also helped me build this whole setup, the plan, the scripts and the experiments. The model itself runs locally.

## Two models don't fit in 32 GB

Mellum and the writing model in [Strata](https://github.com/niko1221/strata) did work together, but left little space for anything else. I need space for other apps as well.

I tried Strata to take advantage of expert offloading, but I decided not to use it for a good reason: Strata cannot load an adapter, so you need to have a merged copy of the model for each adapter. The best 8-bit merged version kept its voice score (+1.75) but the smaller one clearly lost some (+1.10), and having one merged version for each adapter is not scalable for several tasks.

The pivot I made was to use llama.cpp with the adapter not merged, and load it on the fly. Qwen4-35B (Unsloth UD-IQ3_XXS, 17.2 GB) works in llama.cpp when the writing adapter is converted to a 44 MB GGUF LoRA. The scale of the adapter can be set in a request. It's 1 for writing, 0 for autocomplete. The voice score is +2.17 over 50 passages and 3 samples, with 33 tokens/s. It's faster than the merged version in Strata (22 to 24 tokens/s) but with a different quantization.

With Mellum and the new Qwen4 setup both loaded, only 8 to 12% of the memory was free.

The fix for the autocomplete is one of the findings that I found most useful for my readers, because it didn't require any training. Qwen4 alone with its usual fill-in-the-middle prompt got only 11 lines out of 160 exact. I modified the prompt in two ways: the typed part of the line is now after the `fim_middle` marker, and the last partial word is generated again with a grammar that enforces a match. This takes the score from 11 to 82 out of 160. For comparison Mellum gets 88 out of 160. So one model can do both tasks, writing and autocomplete.

The downsides are that if you ask for a completion while a passage is being written, it will wait until the end (8.9 s in one test), and it will only complete one line.

## From notes to a post

I have written the new `blog` command. This blog post was written using this command: it asks me one question at a time, agrees on a plan of sections with me, then writes the post section by section using ordered notes. I have also added `/preview` and `/commit`: `/preview` opens the blog post in my browser, and `/commit` commits the blog post together with its notes and images.

This is the console during the interview:

![The blog command in the pi console, asking questions one at a time](/assets/img/local-ai/interview.png)

The model doesn't really expand on its input, and when it's asked for 400 words it invents an opinion, so I need to provide the length.

Two models are involved, but they are the same Qwen4 loaded once in memory. The planner is plain Qwen4, without the adapter and with a little thinking. It interviews me, agrees on a plan with me, writes the notes of each section, and can read the whole post. The writer is the same Qwen4 with my adapter turned on and thinking off. It only gets the notes of one section and turns them into my voice, because it was trained on single passages.

The downside is that the writer doesn't know what the other sections say. When the notes repeat a fact, the post repeats it too. In this post, the same sentence about checking the meaning came back three times. So the planner now has to give each fact to one section, and a small script looks for sentences that say nearly the same thing.

The pi configuration runs everything through pi, using an agents directory that holds the prompts, offline, with thinking off for the writer. The system prompt for the writing (`write.md`) is short:

> You turn a plain draft or rough notes into a passage of Tarek Ziadé's blog, in his own voice. Keep every fact, name, number, link and opinion of the input and add none. Markers such as [CODE 1] and (L1) are copied exactly. Answer with the passage only.

The requests for the writer need to look like the training data, with reasoning effort disabled, a temperature of 0.7 and a `top_p` of 0.95. If you modify the prompt or enable thinking, the results are not valid.

## What's next

In the longer term, I want to use bigger models, which means offload. Size is also a limit for the writing. The planner is a 35B model, compressed to 17.2 GB to fit on my laptop, so it won't catch every repetition or contradiction. When it checked this post, it found the repeated sentences but missed two mistakes about how the blog command works. I still have to read the whole post myself.

I have been fixing offloading in Transformers itself for MoE models, by streaming the experts directly from the SSD through a bounded slot-pool cache, where the routers in the next layers are guessing which experts should be prefetched. It is exposed through the `experts_offload` option in [the Transformers PR](https://github.com/huggingface/transformers/pull/50717).

I've written [a blog about it](https://huggingface.co/blog/moe-expert-streaming) where I am using Qwen3.8-Flash-Next with 121 GB of experts on my 32 GB Mac, and I am within 6% of Strata on token generation.

I am also looking into adding a `--adapter` option to `transformers serve`, through [the PEFT draft](https://github.com/huggingface/transformers/pull/52460). This PR introduces a `--adapter name=path_or_repo` option in `transformers serve` that loads one or several PEFT adapters on the model passed on the command line, and the model name of the request is used to decide which adapter will generate the answer. This allows having several adapters sharing a single copy of the base model, one for each task. It refuses to be used with `--continuous-batching`, where the requests in a batch could require different adapters, and I have not tested it with `--compile` or `--quantization`.

The plan is to have a single Qwen4 model in memory, with a small adapter for each task - writing, Python code for the transformers project, maybe autocomplete - that will be selected on each request. I haven't started the coding adapter yet.

The next step is to start coding with Qwen and see how it holds. I am also looking into fine-tuning a model to work with transformers, but it's tough.

## How people will take it

I have no big doubts about the technique, but I wonder how people will react when they know I expand my notes to full writings with the model. People tend to be upset about this. The use of the model is disclosed: posts written with it are still AI-assisted. The note at the bottom of the blog only says "Some of the content may be generated by AI", and for this post I want a clearer note: this post was written from my notes with a local model running on my own laptop.
