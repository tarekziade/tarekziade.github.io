---
layout: post
title: "What if AI wrote the patches, but humans kept the conversation?"
date: 2026-12-23
author: "Tarek Ziade"
tags: [Open Source, AI Agents, Python]
---

Everybody complains about AI slop in pull requests, and the usual answer is to write a policy
about which tools contributors can use, or to add a bot that filters the other bots.

Don't get me wrong, I get why maintainers do this. Reviewing a patch nobody really wrote is no
fun. But most of our interactions happen around patches, and anyone can generate one in two
minutes now. So I've been wondering why we still ask contributors to send us code, and what a
project would look like if it stopped taking patches and people contributed what they know.

I built a small prototype to play with the idea, called
[Common Ground](https://huggingface.co/spaces/tarekziade/common-ground). It's a fake project with
fake people and a fake agent, so it proves nothing.

## Two thirds of my patch got dropped

[RiT](https://github.com/tarekziade/rit), my Rust in Time experiment, found a slow spot in
NetworkX, in the graph traversal behind betweenness centrality. No Rust needed this time, the
Python could just be better. I reworked the suggestion by hand and sent
[a pull request](https://github.com/networkx/networkx/pull/9154) with three changes and a nice
table showing 1.18× to 1.28×.

Then the maintainers looked at it. One of them doubted that `D.get(w)` was faster than
`w not in D` followed by `D[w]`. I ran it on Python 3.12 to 3.15, and it depends. On a dense
graph, `get` wins clearly on 3.13 and 3.15, and loses on 3.12. Another maintainer preferred the
original logic because it was easier to follow, and I can't really argue with that.

What got merged is the one change that helps everywhere, iterating over `G._adj` instead of `G`.
That's about 1.2× on sparse graphs, and 1.04× to 1.07× on dense ones. It's basically a one-liner.

The useful thing I brought was "this loop is slow, and here's why". I could have put that in an
issue with the benchmark, and I think we would have ended up with the same line.

## What maintainers actually want

I talked about this with Hynek Schlawack, who maintains attrs. The project had its own debate
about AI contributions, and its
[policy](https://github.com/python-attrs/attrs/blob/main/.github/AI_POLICY.md) is refreshingly
direct. They won't police your tools, but you have to understand and own what you send, and
please don't "poison human interactions with LLM-generated text".

Hynek cares a lot more about expertise, context, actionable issues and relationships with
contributors than about unsolicited generated patches. Maintainers often had to rewrite
contributions before AI too, but they were also investing in someone who might stick around.

## No patches, please

In a project that doesn't take patches, you'd open a discussion. You'd bring a bug with a way to
reproduce it, a profile from production, or a good reason why the API everyone is excited about
is going to hurt. People argue about it (that part doesn't change), and if they agree, they write
down what should be done, what must not break, and how to check it.

You can call that a prompt, since an agent is going to read it. I'd call it a specification, the
thing we've always been told to write before coding and mostly didn't.

You also wouldn't need to know the code base to be useful. If you know everything about some
obscure file format, you can help even if you never want to see the parser.

## Whose agent is it anyway?

The part I like the most is that the agent belongs to the project.

Today, every contributor shows up with their own agent and their own setup, and the maintainers get
to explain the same convention over and over in reviews, to people who will paste the explanation
back into a chat window.

If the project runs the agent, the maintainers pick the model, the conventions, the tests and
the past decisions it has to know about. When it does something silly, they fix the setup once.
And if they'd rather write the code by hand or use a codemod, that's fine too.

I also discussed this with Paul Everitt, who raised the idea of tooling that is more social, more
connected to the project, more deterministic, and better aligned with how developers want their
code written. My prototype doesn't do much of that, but I'd like to use such a tool.

## Won't people just generate the issues?

Of course they will. I'd still rather skim a page of text than review 600 lines of diff, and you
can put some cheap rules in front, like asking for a benchmark with a performance proposal or a
reproducer with a bug. In Transformers we have a simple linter that limits the length of PR
explanations. It can't tell whether you mean what you wrote, though, so somebody still has to read
the thing. We might just move the slop from the PRs to the issues.

## Trying it on a fake project

You can click through the whole Common Ground demo in about three minutes. The library is called
`trellis`, it doesn't exist, and the benchmark numbers and the agent runs are scripted. There's no
LLM behind it.

Maya finds out that a serialization function is slow and posts a profile. Joon asks if anybody
will notice the difference. Rafael remembers that lazy proxy objects broke the last time someone
touched that code.

<img src="{{ '/assets/img/common-ground/discussion.png' | relative_url }}" width="1800" height="1995" style="max-width:100%;height:auto" alt="A discussion thread where Maya shares a profile and other community members raise concerns" loading="lazy">

That turns into a specification, with Rafael's proxies in the acceptance criteria. You play the
maintainer: you approve it and hand it to the agent.

<img src="{{ '/assets/img/common-ground/specification.png' | relative_url }}" width="1800" height="1500" style="max-width:100%;height:auto" alt="The approved specification with its acceptance criteria and version history" loading="lazy">

The first version is faster, and it breaks the proxies. There's a test for it because Rafael spoke
up before any code was written.

<img src="{{ '/assets/img/common-ground/report-failed.png' | relative_url }}" width="1800" height="1500" style="max-width:100%;height:auto" alt="The report for the first attempt, faster but failing the nested proxy test" loading="lazy">

You send it back, the second version passes, and you accept it (the agent can't accept its own
work, I insisted on that one). The project keeps a record of the decision, and Maya gets the
credit without having sent any code.

<img src="{{ '/assets/img/common-ground/decision.png' | relative_url }}" width="1800" height="1500" style="max-width:100%;height:auto" alt="The decision record, crediting Maya and the others who shaped the change" loading="lazy">

It all works beautifully, which is easy when you write the script yourself.

## The parts I can't solve

The big one is learning. You get to know a code base by sending a bad patch and having someone
patient explain why it's bad. My NetworkX patch is a decent example. If newcomers never write
code, I don't know where the next maintainers come from.

Maintainers would also get more power. They already decide what gets merged, and now they'd be the
only ones producing code as well. If they ignore you and you're right, you can't show up with a working
patch to prove it. You can fork, but that's a bit extreme for a bug fix.

Someone still has to read what the agent wrote and own it when it breaks in production. I'd like to
think it's easier when you wrote the specification yourself, but I haven't tried any of this on a
real project, so I can't tell.

And I'm not going to open a discussion and write acceptance criteria to fix a typo.

## Where this leaves me

I don't think projects should close their pull requests tomorrow. Something in between sounds
more realistic, where you start with a discussion by default and the people the project already
knows keep sending patches.

What I'd like to try next is the same thing with a real agent, on a small real project, with
people who are allowed to be annoyed by it.

I like writing code, and I don't plan to stop. But what I like in open source is building
software with other people, and sending code is just one way of doing that.

Go play with [the prototype](https://huggingface.co/spaces/tarekziade/common-ground) and tell me
what's wrong with it. An issue will do. 😝
