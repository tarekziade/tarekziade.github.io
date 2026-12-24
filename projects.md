---
layout: page
title: Projects
permalink: /projects/
---

# Professional Work

A high-level overview of my last few years as a software developer.

## <img class="company-logo" src="{{ '/assets/img/hugging-face.svg' | relative_url }}" alt=""> Hugging Face
{: #hugging-face}

Since January 2026, I have been building tools that make Transformers developers' lives easier, designed for agents first. I also write about this work on [my Hugging Face blog](https://huggingface.co/tarekziade/activity/articles), and the [HF: Year One]({% post_url 2026-12-02-hf-year-one %}) post gives a full recap.

- **[mlinter](https://github.com/huggingface/transformers-mlinter)**  
  - A fast, AST-based linter that turns Transformers maintainers' expertise into deterministic rules for model code (68 rules and counting, written by maintainers).  

- **[Runnable Markdown](https://huggingface.co/blog/huggingface/runnable-examples)**  
  - Docs that test themselves: Markdown examples in hf-doc-builder that run as tests in CI, so snippets never drift from the code.  

- **[Transformers CI dashboard](https://transformers-ci.huggingface.cool)**  
  - An OpenTelemetry-based observability platform for Transformers CI that grew into a full app for maintainers: failure reports, benchmarks, project health and agent actions.  

- **[Serge](https://github.com/huggingface/serge)**  
  - An AI code reviewer summoned from a pull request. It checks out the project in a CI runner and bases its comments on real linter and test output.  
  - Also powers an agent pipeline that fixes nightly CI failures: 29 fixes landed over ~80 days with an open-weight model.  

- **[relore](https://github.com/huggingface/relore)**  
  - Repository memory for agents: indexes issues, PRs and review discussions next to the code, so agents (and CI jobs) know what was already decided or fixed.  

- **[Model Integration Contracts](https://github.com/huggingface/transformers-mic)**  
  - Shrinks models into tiny fixtures with the same layer kinds, so integrations can be tested on CPU in seconds. Also runs against Sentence Transformers and vLLM.  

- **[transformers-perf](https://github.com/huggingface/transformers-perf)**  
  - Daily benchmarks on main and on PRs, with noise control, memory and profiling reports surfaced on the CI dashboard.  

- **Performance side quests**  
  - [MoE expert streaming](https://huggingface.co/blog/moe-expert-streaming): running a ~180B MoE model on a 32GB MacBook, from 0.16 tok/s to 13.9 tok/s.  
  - [KernelAtlas](https://github.com/tarekziade/kernelatlas): a deterministic search for the best combination of Hub kernels.  

## <img class="company-logo" src="{{ '/assets/img/mozilla.png' | relative_url }}" alt=""> Mozilla
{: #mozilla}

- **[RustNN](https://github.com/rustnn/rustnn)**  
  - Created RustNN, a Rust implementation of the W3C WebNN specification aimed at bringing WebNN to Firefox, with ONNX and CoreML backends validated against the WPT conformance tests.  
  - Exposed it to Python through `pywebnn` and wrote about it in the [launch post]({% post_url 2025-12-17-building-rustnn-webnn-implementation-rust %}).

- **Firefox AI Runtime**  
  - Designed and built the [Firefox AI runtime](https://firefox-source-docs.mozilla.org/toolkit/components/ml/index.html) from scratch in Gecko.  
  - Developed a **model hub system** for efficient model distribution and execution.  
  - Helped extend the runtime to support **native backends**: ONNX Runtime (C++) and Llama.cpp.  

- **Team Building & Features**  
  - Ramped up a team of ML engineers to create features powered by the runtime:
    - Smart tab grouping  
    - Search and suggest  
    - Link preview  

- **Standards & APIs**  
  - Initiated the [WebExtension AI API](https://firefox-source-docs.mozilla.org/toolkit/components/ml/extensions.html) to expose AI-powered capabilities to extensions.  
  - Represented Mozilla in the **W3C Machine Learning Working Group** and worked with other browser vendors to shape web AI standards.

- **Cloud Inference**
  - Designed and led the deployment of a **litellm-based service** for running inference in the cloud, complementing on-device inference and enabling scalable experimentation.

I wrote about my work at Mozilla on the [Mozilla Blog](https://blog.mozilla.org/en/author/tziademozilla-com/) and [Mozilla Hacks](https://hacks.mozilla.org/author/tziademozilla-com).

## Nuclia

- Contributed to [NucliaDB](https://nuclia.com/vector-database/), a **vector search database** optimized for AI-driven search and retrieval.  

## <img class="company-logo" src="{{ '/assets/img/elastic.svg' | relative_url }}" alt=""> Elastic
{: #elastic}

- **Principal Engineer → Tech Lead**  
  - Began as **Principal Engineer** for Automation & Tooling, then transitioned to **Tech Lead** for **Ingestion features** in Enterprise Search.  

- **Connectors Project**  
  - Founded and built the [**Elastic Connectors project**](https://github.com/elastic/connectors) from scratch.  
  - Led a team to extend and maintain connectors, enabling integration of diverse data sources at scale.  
  - The project became a core part of Enterprise Search.

---

# Side Projects

Outside of my day jobs, I built open source tools to make everyday development tasks easier.

## Python-dev

I was part of the **Python core development team**, with a focus on **packaging
tooling** such as `distutils`.  During that time, I contributed to shaping
several PEPs in the packaging ecosystem and developed features that landed in
the Python standard library.  

Although I eventually stepped back due to the lack of time,
the experience taught me a great deal about large-scale open source
collaboration and the challenges of balancing community needs with technical
constraints.  

## Flake8

I created **Flake8** to combine **PyFlakes** and **pep8** into a single
command for checking Python code. That's where the name *Flake8* came from.

I handed over maintenance of Flake8 many years ago, and the community
continued to develop it. These days, I often recommend
[**Ruff**](https://github.com/astral-sh/ruff), which offers similar
functionality with a much faster Rust-based implementation.  

## Molotov

When we began developing web services like Firefox Sync at Mozilla, we
needed a reliable way to run load tests at scale.

Plenty of tools already existed, but none were simple enough to let us build and
execute tests quickly. At first, we used a central HTTP service to coordinate
agents that ran the tests. Soon we were spending too much time scaling the
testing framework itself.
We eventually shifted to using cloud vendor orchestration services and existing
dashboard systems for centralized result collection.  

That experience shaped **Molotov**. I kept the Python CLI simple so developers
could run a load test from a single host with one command.

I still use it from time to time today whenever I need to run performance tests
on my personal and professional projects, and try to keep Molotov up-to-date.

[Molotov Documentation](https://molotov.readthedocs.io/en/stable/)  
