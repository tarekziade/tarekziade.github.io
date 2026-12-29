# Raw notes: Local AI: coding, completion, writing

This is the interview behind the post, as I typed it. The questions of the model are quoted.

> I've read the plan, the README, the index and the status document. What's the post about in one line, and who is it for?

before you ask me questions, read the slide here 

https://tarekziade-local-fim-nvim.static.hf.space/#1

(from 1 to 7)

> I've read the slides. Now my first question: is this post a retelling of that slide deck for the blog, or a different piece that uses it as a starting point?

the post will be explaining how I started to move to local AI with the FIM running with Mellum
and then I wanted to create a model to help me write blog posts that sounded like me, 
and then I realized it would be impossible to run both at th same time on my macbook 32G so I pivoted to 
using lora adapters on the top of qwen 4 to load only one model for all stuff (FIM can be done with base qwen)

> Got the arc. What pushed you to start moving away from cloud AI in the first place — was there a moment or a reason?

I want to prove that its possible to work with AI locally and not reky on a 3rd party and pay for a subscription

> Good. What surprised you most while building this — anything that didn't go the way you expected?

I was happy to find years of bloging and it was pretty easy to fine tune the model to write like me.
at some point I tried to run some of the models in strata to also benefit from expert offload but
it seems not possible at this point to mix both (adapters+expert offload)

> Interesting. So the Strata attempt with expert offload didn't work out — did you still end up using Strata at all, or did you drop it completely for the final setup?

no I went with llama.cpp and switching to the adapter on the fly works nicely. 
but longer term I want to have bigger models, so I need to offload stuff. I am looking at adding and --adapter option to transformers serve for this, via PEFT draft https://github.com/huggingface/transformers/pull/52460

> I've read the PR. Question: how do you judge the writing adapter today — does it produce text you'd actually publish, and what still fails?

it works failry well and is not seen as AI generated text

> One more: do you have any doubts or worries about this — for instance about people using your adapter to write as you, or about how much of your voice the model actually captured?

not really - what striked me is that the qwen4 model saw some of my old blog posts, it generated portion of it.
I also wonder how people will react knowing that I just expand my notes to full writings using this. people tend to be upset about this.
I also want you to explain how you interview me and show the blog command and the pi config, I took a scr eenshot of our interactions

> That's enough for now. Here is the order I propose, one line each:
>
> 1. Introduction — why I want to work with AI locally: no subscription, no third party.
> 2. Step one: code completion in Neovim with Mellum, a small local FIM model.
> 3. The writing model: fine-tuning on my 267 old posts turned out easy, and it surprised me by reproducing parts of them.
> 4. The memory wall: 32 GB, two models can't coexist, Strata's expert offload can't mix with adapters, so I pivoted to llama.cpp with an unmerged adapter on Qwen4.
> 5. From notes to post: the blog command, the pi config, how the interview works, and the screenshots of our exchanges.
> 6. What's next: one Qwen4 with one adapter per task, the `--adapter` option I proposed for transformers serve, and bigger models via offload.
> 7. Closing: how people react when they learn notes get expanded by a model, and my disclosure note.
>
> Agree, or want to add, cut or reorder?

for 3. the surprise was that the model already knew my posts. also look a the project notes how the fine tune was done,maybe some extracts
for 4. say that I need room for other apps

## Added later, while revising

"I want to demonstrate that you can work with AI locally, without depending on a third-party and paying for a subscription" ->
"By the end of 2027 I want to fully work with AI locally,  without depending on a third-party and paying for a subscription"

also for what's next, I need to start coding with qwen to see how it holds. on this I am also looking at fine tuning for working with transformers but it's hard

for the opening add this quote, I love it: "local AI is about taking ownership of the tools that mediate my intellectual work"
