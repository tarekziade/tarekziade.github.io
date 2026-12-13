---
layout: post
title: "Rust in Time! Don't replace Python with Rust."
date: 2026-12-13
author: "Tarek Ziade"
tags: [Python, Rust, AI Agents, Transformers]
---
{% assign rit_repo = "https://github.com/tarekziade/rit" %}
<img src="{{ '/assets/img/rust-in-time.svg' | relative_url }}" width="1200" height="630" style="max-width:100%;height:auto" alt="Rust in Time: write Python, run Rust. Python source goes through profiling, agent synthesis and validation into a cached Rust implementation, with guarded dispatch and a Python fallback." loading="lazy">

It's interesting how, over the last decade, people have repeatedly predicted the
disappearance of Python in ML. At some point, we had the Julia trend. Now we have the Rust
trend.

Don't get me wrong, Rust is amazing. I would use it over Python for many use cases. But the
truth is, Python is just nicer to write and read.

The new version of the prediction is that Python will disappear because developers will use
agents and won't read code anymore. Even I thought at some point that this could happen. But
I'm not so convinced anymore. I feel like we'll still want to look at our beautiful Python
code as developers, because it's still one of the closest things we have to plain English to
express an application.

And Rust? Sorry, but I don't particularly enjoy reading or writing it. 😝

So here's the thing that bugs me. If agents can deal with implementation complexity, why
should humans give up readable programming languages? The usual answer to "Python is slow"
has been to rewrite the hot parts in C, then Cython, now Rust, and from then on maintain two
languages. Agents could make that rewrite cheaper, sure. But they could also make it
unnecessary: let me write my high-level Python apps, and do your Rust magic at runtime.

That's the idea behind a small experiment I've been building, called Rust in Time (RiT). The
Python source stays the source of truth. The Rust is a disposable artifact that the runtime
generates, checks, caches and throws away when the Python changes. Write Python, run Rust.

This post is about what I built, what worked, and what clearly didn't. Short version: on
small pure-Python programs it works, sometimes because the agent found a better algorithm
rather than because of Rust. The unmodified ROUGE evaluation of a news summarization test set
ran 2.48× faster with the same scores (to the four decimals the script prints). And my main target, making Transformers text
generation faster, didn't move at all. The code, the tests and a much longer
[research log]({{ rit_repo }}/blob/main/RESEARCH.md) with all the raw numbers are in the repo.

## What happens when you type `rit app.py`

The promise is that you replace `python app.py` with `rit app.py` and nothing else changes.
Here's a real transcript, with Claude as the backend, on a little prime-counting script (trial
division, the kind of code everybody writes once):

```
$ time python examples/primes.py
primes below 300000..300004: 129985
python examples/primes.py  1.15s user 0.01s system 99% cpu 1.162 total

$ time rit examples/primes.py
primes below 300000..300004: 129985
[rit] profiled in 1.26s: Python 100% / native 0% of profiled time, 150 hot functions (95 with runtime types) -> ~/.cache/rit/profiles/f565c7537f4fbccd
[rit] optimising in the background with claude (log: ~/.cache/rit/profiles/f565c7537f4fbccd/optimize.log); later runs use the results
rit examples/primes.py  1.33s user 0.02s system 98% cpu 1.374 total

$ cat ~/.cache/rit/profiles/f565c7537f4fbccd/optimize.log      # two minutes later
[rit] 3 hot functions analysed, 2 eligible, 1 selected for synthesis with claude
[rit] count_primes(int) -> int: synthesising [literal, optimized]
[rit]   literal#1: correct; speedup 51.10x (native fraction 100%)
[rit]   optimized#1: correct; speedup 3703.79x (native fraction 100%)
[rit] count_primes: ACTIVE (optimized, 3703.79x, 23s synthesis, $0.091)
[rit] optimisation finished in 107s: 1 active, 0 rejected

$ time rit examples/primes.py
primes below 300000..300004: 129985
rit examples/primes.py  0.02s user 0.01s system 19% cpu 0.165 total

$ time rit examples/primes.py
primes below 300000..300004: 129985
rit examples/primes.py  0.02s user 0.01s system 95% cpu 0.030 total
```

Three different things happen here. The first `rit` run is your program under a profiler (1.37
s instead of 1.16 s), and it returns when your program does. The optimization runs afterwards
in a detached process: 107 seconds and 9 cents, during which the script keeps working at normal
speed. Later runs use the native, the first one paying a one-time load cost (0.165 s). One
confession: I ran this with `RIT_FUTURE_RUNS=1000`. With the default assumption of 50 future
runs and no cost history, RiT decides a one-second saving isn't worth a couple of minutes of
agent time, and politely does nothing. I checked. (And "correct" in that log means "passed
validation", nothing stronger. More on that later.)
([transcript and generated code]({{ rit_repo }}/tree/main/benchmarks/results/blog_demo))

The profiler is cProfile for timings plus `sys.monitoring` to record argument types and a
bounded set of real inputs. RiT then looks for functions it can handle: module-level functions
over ints, floats, bools, strings, and lists, tuples and dicts of those, with no I/O, no global
writes, no generators and no tricky aliasing. `is_prime` was eligible too, but every call to it
comes from `count_primes`, which bundles it, so optimizing it separately would save nothing.
For each selected function, the model writes Rust, and RiT compiles it, tests it against
CPython in a sandboxed process, benchmarks the whole call (argument conversion included) and
keeps it only if it's at least 1.2× faster.

## Getting in without touching the code

The part I underestimated is how you actually swap a function in a program you're not allowed
to modify.

Monkey-patching a module attribute after import doesn't work in general, because by then
someone may have done `from module import f`, stored `f` in a registry or captured it in a
closure. `sys.monitoring` (PEP 669) is great for observing calls, but it can't return a value
instead of running the function. PEP 523 frame evaluation hooks could do it, but there's only
one per interpreter, and TorchDynamo already uses it. Picking a fight with `torch.compile`
seemed like a bad idea for a project that wants to live in the ML ecosystem.

So RiT does something boring: it rewrites the module's AST at import time. A `sys.meta_path`
finder intercepts the import of any module that has a cached native, and right after the
`def` it inserts a rebinding:

```python
def count_primes(limit):
    ...
count_primes = __import__('rust_in_time.runtime', fromlist=['install']).install(count_primes, ('201308273d18815db40d',))
```

Because the rebinding happens before any other code in the module runs, every later reference
sees the native dispatcher. The source on disk is untouched and the rewritten bytecode is
cached. The rewrite only happens if the function's AST hash (and those of the helpers it calls)
still match what was optimized, so editing your Python sends you back to Python until RiT
re-optimizes. It works the same for third-party code in `site-packages`, which matters later.
What it can't cover is a module imported before RiT started, or code without Python source.

The dispatcher is a small piece of fixed Rust
([`rust/rit_runtime`]({{ rit_repo }}/blob/main/rust/rit_runtime/src/lib.rs)) shared by every generated extension.
Conceptually:

```python
def dispatch(*args):
    if not guards_pass(args):          # exact types: a bool is not an int here
        return python_version(*args)
    try:
        return native(*args)
    except Fallback:                   # e.g. an intermediate value overflowed i64
        return python_version(*args)
    except Panic:
        return python_version(*args)
```

The guards are deliberately strict. `True` is an `int` in Python, so a function profiled with
ints that suddenly gets a bool goes back to Python. Same for int subclasses, `IntEnum`
members, strings with lone surrogates and integers that don't fit in 64 bits. The generated
code uses checked arithmetic helpers (`ck_add`, `ck_mul`, Python-style floor division and
modulo), so instead of wrapping around on overflow it asks to be re-run in Python, which is safe
because these functions are pure. A native call costs 21 ns against 18 ns for an empty Python
function, and a guard miss 31 ns. Converting data is what's expensive: about 2 ns per list
element, which will matter later.

## Somebody already did (most of) this

Before going further, I want to be honest about the neighborhood, because Python-to-Rust with
an agent is not a new idea and I don't want to pretend it is.

[fast-anything](https://github.com/EL4CTEO/fast-anything) is the closest project I found, and
it's good. (I read its source at v3.0.0, commit
[`77167b9`](https://github.com/EL4CTEO/fast-anything/tree/77167b987b3c), released the day I
finished this post.) It profiles
your app, records real calls of a hot function, hands the work to a coding agent (`--agent
claude` or `codex`) that writes a PyO3 port, replays the calls with edge cases and held-out
inputs, and benchmarks candidate and baseline interleaved, with a noise estimate, which is
more careful than what RiT does. That's my core loop.
[Rust Anything](https://github.com/erkamyaman/rust-anything) records, replays and gates an
agent's port, aimed at migrating code to Rust for good.
[Codeflash](https://github.com/codeflash-ai/codeflash) has LLMs generate several optimization
candidates for Python code, tests and benchmarks them, and opens a pull request with the best
one, so "multiple candidates, picked by measurement" isn't mine either.
[Rextio](https://github.com/rextio/rextio) compiles typed Python functions to Rust ahead of
time with Python fallback wrappers, and no LLM. There's also an
[`agentic-compiler`](https://pypi.org/project/agentic-compiler/) package (0.1.0, its only
release) that describes exactly "runtime-adaptive compilation: auto-profile, auto-compile,
hot-swap". In its source, though, the Rust generator returns "Procedural Rust generation v2
not yet implemented. Use manual Rust kernels.", and there's no LLM code in it. And the runtime
tricks (guards, specialization by observed types, deoptimization, persistent caches) come from
decades of JIT work: Self, HotSpot, PyPy, [Numba](https://numba.readthedocs.io/), and
[TorchDynamo](https://docs.pytorch.org/docs/stable/torch.compiler_dynamo_overview.html).

What I haven't seen elsewhere, as far as I can tell in December 2026, is the runtime side
applied to agent-written code. In fast-anything v3, a Python port edits the function's file:
the original body is kept as `_name_python`, and the public function calls the native module
whenever it imported, falling back only on `ImportError` or `FAST_ANYTHING_DISABLE=1`. RiT
leaves the files alone, works on libraries in `site-packages` too, checks types on every call,
falls back on anything unexpected, and can compare a sample of native results with Python at
runtime. Whether that's a meaningful difference or a different packaging is for the experiments
to show. The longer comparison is in [`docs/prior-art.md`]({{ rit_repo }}/blob/main/docs/prior-art.md).

## Agents as optimizers, not just translators

Compilers do change algorithms sometimes. Clang turns a loop summing `0..n` into a closed-form
multiply (I checked: no loop left at `-O2`), and it recognizes loops that are really a `memset`.
But each of those is a narrow rewrite, written in advance and designed to preserve the
program's semantics. I don't know of a mainstream compiler pass that turns a nested pairwise
comparison into a hash lookup. An agent searches a much wider space, and the runtime checks the
result by testing, which is weaker than a transformation that is correct by design. That's both the
opportunity and the risk.

So for every function RiT asks for two candidates: a *literal* translation that keeps the
structure of the Python code, and an *optimized* one where the model may use any algorithm it
wants, provided all observable behavior (results, exceptions, dict ordering, float rounding)
stays the same. Both go through the same validation, and RiT keeps the faster of the ones that pass.

Here's `pairs_with_sum` from the benchmark suite, and part of what Claude wrote for it (the
full file has a `HashMap` branch for wide value ranges):

```python
def pairs_with_sum(xs, target):
    count = 0
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if xs[i] + xs[j] == target:
                count += 1
    return count
```

```rust
    if range <= 4_000_000 {
        let size = (range + 1) as usize;
        let mut seen: Vec<u64> = vec![0; size];
        for &x in xs.iter() {
            let c = t - x as i128;
            if c >= lo && c <= hi {
                let idx = (c - lo) as usize;
                count = match count.checked_add(seen[idx]) {
                    Some(v) => v,
                    None => return Err(RitError::Fallback),
                };
            }
            let xi = (x as i128 - lo) as usize;
            seen[xi] += 1;
        }
    } else {
```

([full generated file]({{ rit_repo }}/blob/main/benchmarks/results/synthesized/inversions.pairs_with_sum/optimized-1/generated.rs))
It counts, in one pass, how many earlier elements complete each pair, does the arithmetic in
`i128` so `target - x` can't overflow, and hands back to Python if the count ever would. "O(n)"
needs care, though. The dense branch is O(n + R) for a value range R, so on 3,000 elements it may
still zero a 32 MB array. The hash branch is O(n) expected but quadratic in the worst case if
keys collide (Rust's default hasher is randomized, which makes that hard to trigger on purpose,
not impossible).

`count_inversions` became a merge sort with insertion-sort runs (O(n log n), worst case
included). `count_primes` became a segmented sieve with a `Fallback` to Python above 10¹². When
I regenerated it for the transcript above, Claude wrote another segmented sieve, this time
without that limit, so a huge input would make it grind instead of handing back to Python. Same
answers on everything validation tried, different resource behavior, same prompt. `matmul` got
its loops interchanged into i-k-j order while still adding the float terms in the same order, so
results should be bit-identical, and were on every input tested.

Validating those rewrites raised a problem I hadn't anticipated: the interesting inputs, the big
ones, are exactly where CPython is too slow to serve as the reference. So RiT uses the
already-validated literal translation as a second oracle and compares the two Rust versions on
inputs up to 100× larger than anything observed. That's old-school N-version programming, with
its old-school weakness: it only helps when the versions fail independently, and here both come
from the same model with the same prompt rules about Python semantics. If the model
misunderstands how Python rounds something, both versions can make the same mistake and agree
perfectly. At best, the oracle catches bugs the algorithm change introduces, on the inputs it
happens to generate, and it can't catch misconceptions the two share. CPython, on smaller inputs,
stays the real reference.

The model doesn't always win. On the LCS dynamic program in the ROUGE experiment below, the
"optimized" version was slower than the literal one. Claude didn't find a better algorithm for
that DP (which doesn't mean there isn't one, only that this search didn't produce it). RiT kept the literal translation. I don't trust what the model says about its code. I
trust what the benchmark measures.

## What the numbers say (and what they don't)

The benchmark suite is six small pure-Python programs, four PyTorch programs and the
Transformers script. I'll stick to results that taught me something; everything is in
[`benchmarks/results`]({{ rit_repo }}/tree/main/benchmarks/results), including the generated Rust for every function.

Per function, on the same recorded inputs, through the normal Python call (conversion
included), with every variant matching CPython exactly on those inputs:

| function | mypyc | RiT literal | RiT optimized |
|---|---|---|---|
| `pairs_with_sum` | 10.8× | 77× | 9,452× |
| `count_primes` | 1.6× | 52× | 3,794× |
| `count_inversions` | 11.9× | 355× | 3,151× |
| `matmul` | 2.9× | 25× | 117× |
| `run_length` | 3.8× | 2.9× | 3.0× |
| geometric mean, 13 functions | 2.5× | 16.3× | 56.3× |

The huge numbers in the last column are mostly the algorithm, not Rust. Going from O(n²) to
O(n) on 3,000 elements would give a large factor in Python too, and the factor grows with n, so
"9,452×" describes these inputs and not much more.

I wanted to know how much of it is Rust, so I wrote Claude's algorithm back in Python by hand
(once with a dense list like Claude's version, once with a dict, which is what I'd actually
write) and timed everything on the program's own six inputs:

| `pairs_with_sum`, n = 3,000 | per call |
|---|---|
| Python, original O(n²) | 88.8 ms |
| Rust, literal translation, O(n²) | 1.53 ms |
| Python, one pass with a dense list | 179 µs |
| Python, one pass with a dict | 134 µs |
| Rust, Claude's one pass | 9.1 µs |

The better algorithm alone, still in Python, is 661× faster than the original and 11× faster
than the Rust translation of the original. Rust adds about 15× on top of that. (The literal
translation measured 58× here and 77× in the table above; per-call numbers move between runs.)
On 300,000 elements the Rust advantage over the dict version is about 17× with small values,
and only 3× when values are spread over ±10¹², where both spend most of their time in a hash
table. So for this function, the agent's idea was worth much more than the language.

That makes me think RiT should also ask for an optimized *Python* candidate. It needs no
compiler and no native code to trust, and here it would have captured most of the win. Rust
would then be a second step for functions where another 15× still matters.
([script]({{ rit_repo }}/blob/main/benchmarks/pairs_algorithm_vs_native.py),
[results]({{ rit_repo }}/blob/main/benchmarks/results/pairs_algorithm_vs_native.json))

mypyc is the deterministic baseline I could run: the same source, annotated with the types RiT
observed, nothing else. It's not a perfectly fair fight. mypyc keeps Python's
arbitrary-precision ints, while RiT specializes to `i64` and falls back on overflow, a
speculation mypyc doesn't make (a compiler could, with profile data and a deoptimization path,
but mypyc doesn't). And mypyc refused three functions until I relaxed its
rule about unannotated empty dicts, since RiT promises no manual annotations. mypyc did win
`run_length`. I couldn't try Numba because my disk was full at the time, so that comparison is
still missing.

Per-function speedups also overstate what you see when running a program. Here's `primes.py`
end to end, interleaved over 9 runs:

| | median |
|---|---|
| `python primes.py` | 1,142 ms |
| `rit` with the literal translation | 54 ms |
| `rit` with the segmented sieve | 30 ms |
| `python -c pass` | 15 ms |

Per call, the sieve is about 72× faster than the literal translation. End to end, it's 1.8×,
because both are already close to the cost of starting Python at all. Across the six
pure-Python programs, end-to-end speedups ranged from 3.1× (`lists`, where the biggest cost is
`main` building the input data, which RiT can't touch) to 35.9× (`primes`), always with
byte-identical output. The first run after a new native is built is slower (0.17 to 0.71 s
instead of 0.03 to 0.23 s); I suspect macOS checking the signature of a new binary, but haven't
isolated it.

Profiling isn't free either. On call-heavy programs cProfile made the first run 3 to 6× slower;
in one case the profiled time of a single function (1.9 s) exceeded the whole unprofiled
program (0.58 s). Primes got off lightly at 18%.

## The economics of thinking slowly

A JIT has to decide in microseconds whether compiling something is worth it, because your
program is waiting. RiT optimizes off the critical path and caches the result on disk, so it can
afford a minute of agent time and a few cents per function, if the function runs often enough
to pay that back. That's what I mean by persistent agentic compilation. Persistent compile
caches aren't new (Numba and Inductor have them); what changes is that an expensive search for a
*better algorithm* becomes affordable.

So RiT estimates the payoff first: expected future runs × time saved per run, minus the cost of
synthesis, build and validation (the median of past costs once it has some). My own tests broke
at one point because the cost model, correctly, refused to optimize functions saving 40 ms per
run.

Measured on the pure-Python suite, optimization took 50 to 285 seconds of machine time per
program, which pays back after 65 to 567 runs. The money is a separate account on top: $0.09 to
$0.25 per program, as reported by the Claude CLI for the final synthesis of each function
(superseded attempts aren't counted, so these are lower bounds).

## The Transformers part didn't work

This was one of my main motivations. I wanted the unmodified Hugging Face example (load
[SmolLM2-135M](https://huggingface.co/HuggingFaceTB/SmolLM2-135M), greedy `generate` with 128
new tokens) to get faster under `rit`. It runs fine, and the generated tokens are identical
in every configuration I tried (CPU and Apple GPU, batch 1 and 8, with and without
`torch.compile`). But it's not faster.

RiT found exactly one eligible function in Transformers: `fetch__all__` in
`transformers/utils/import_utils.py`, a little parser that pulls `__all__` out of module source
text and runs 3,421 times during `import transformers`. It went native inside the unmodified
library, and the import got about 57 ms faster (820 ms vs 877 ms with natives disabled, median
of 7). Generation didn't move:

| CPU, batch 1, interleaved | total | per token |
|---|---|---|
| python | 1.145 s | 8.67 ms |
| rit | 1.134 s | 8.64 ms |
| python + `torch.compile` | 0.948 s | 7.29 ms |
| rit + `torch.compile` | 0.937 s | 7.23 ms |

(Side note on method: my first sweep ran these configurations back to back and showed RiT 14 to
24% *slower*. Interleaving the runs made the difference disappear. Never benchmark one
configuration after another on a laptop.)

The Python overhead during decoding is real: cProfile puts it at about 25% of the time on CPU,
and torch.profiler counts 46% of the time outside operators on the Apple GPU with this small
model. But it all sits in `nn.Module.__call__`, `Module.__getattr__` (117k calls for 128 tokens),
the RMSNorm and attention `forward` methods, and `apply_rotary_pos_emb`. Methods that take
tensors are out of reach of RiT's function model, and supporting them would mean guarding on
object layouts and calling back into PyTorch for every tensor op, at which point the native code
saves very little. Graph capture is the right tool, and `torch.compile` does it: 17% less time on
CPU with no help from me.

RiT isn't trying to replace PyTorch, its kernels or TorchInductor; it has to coexist with them.
That took some care. A native function inside a `torch.compile(fullgraph=True)` region broke
compilation ("Attempted to call function marked as skipped"), because Dynamo can't trace an
opaque builtin. RiT now registers the original Python function as a polyfill
(`torch._dynamo.substitute_in_graph`), so Dynamo traces the Python while eager calls use the
native. There's a test for that.

## Evaluation code turned out to be a better fit

So I went looking for ML code with the kind of Python overhead RiT can handle, and evaluation
is full of it. ROUGE, the standard summarization metric, is computed by Google's
[`rouge-score`](https://pypi.org/project/rouge-score/) package in pure Python. It's what
[`evaluate.load("rouge")`](https://huggingface.co/spaces/evaluate-metric/rouge) wraps (stemming
off by default), and the Transformers summarization task guide calls it with `use_stemmer=True`.

I wrote an ordinary eval script: load the
[CNN/DailyMail](https://huggingface.co/datasets/abisee/cnn_dailymail) test split with
`datasets` (11,490 articles), use the first three sentences of each article as the summary (the
classic Lead-3 baseline), and score with `RougeScorer`. RiT profiled it and found the hotspot
without hints: `_lcs_table`, the longest-common-subsequence DP behind ROUGE-L, with 97 million
calls to `max()`, plus `lcs_ind`, which wraps it with a backtrack for ROUGE-Lsum. Claude's literal translations ran 10.1× and 16.8× faster per
call, and the "optimized" ones lost as I mentioned. End to end, interleaved, median of 7:

| | python | rit |
|---|---|---|
| ROUGE, no stemming (the `evaluate` default) | 7.42 s | 3.00 s |
| ROUGE with stemming (as in the Transformers guide) | 14.12 s | 9.92 s |

That's 2.48× and 1.42×, with the four ROUGE scores identical to four decimals, no change to the
script or the library, and 145,424 native calls with zero fallbacks. It cost $0.15 and about a
minute of machine time, which pays back after 15 runs with the default settings. With stemming
on, NLTK's Porter stemmer (a class full of methods) becomes the bottleneck, and RiT can't help
with that yet.

The two functions also show the boundary problem. `_lcs_table` returns the entire DP table to
Python even though the caller only reads the last cell, so the native spends much of its time
building Python ints. `lcs_ind` returns a short list of indices and gets the better speedup. RiT
can't move that boundary, because the caller builds a namedtuple and isn't eligible. The same
effect sank my PyTorch preprocessing benchmark: three helpers that pad and mask token lists
passed validation, then were rejected at 0.57×, 0.81× and 0.85×, because converting each element
costs as much as the C-level work CPython already does on it.

## Correctness, and two things I got wrong

Rust's memory safety says nothing about whether the code computes the same thing as your
Python. Python ints don't overflow, `sum()` of floats uses compensated summation and returns the
int `0` for an empty list, `-7 // 2` is `-4`, `str.split()` has its own idea of whitespace.
Before activating a native, RiT replays recorded inputs, runs edge cases and Hypothesis property
tests, probes the guards with inputs that must go back to Python, checks that arguments aren't
mutated or aliased in the result, and runs the N-version oracle for algorithmic rewrites. One
test fixture is a naive float summation that ignores both the compensation and the
`sum([]) == 0` detail, and validation rejects it.

Another fixture is meaner: a correct triangular-number function with a planted
`if n == 77777 { return Ok(42); }`, on an input validation never generates. It passes validation,
as intended. The test then shows that shadow execution (calling both versions and comparing)
catches it, returns the Python result and permanently deoptimizes the native.

While writing this post, I reran that test with the default settings, and the bug wasn't
caught. The program printed `42` where Python prints `3024591976`, three runs out of three. The
test only passes because it forces shadowing on every call. By default, RiT keeps the shadowing
overhead under 1%, which for a native that's 446× faster means one shadow check every 44,628
calls, plus the first four calls when they're cheap. The bad input is the 301st call. So a
native that is wrong on an input nobody tested produces a silently wrong answer. I've corrected
the research notes. Shadowing is useful for catching drift on cheap, hot functions (the ROUGE
run did 98 shadow checks), but it's not a safety net for rare inputs.

The second thing I got wrong is about security. The model only writes a function body over plain
Rust values; the manifest and bindings are mine, builds run offline in a macOS `sandbox-exec`
profile with no network and no writes outside the work directory, validation runs in a separate
sandboxed process with a memory limit, and the compiled `.so` is hash-pinned. Before any of
that, a static scan rejects `unsafe`, `std::fs`, `std::net`, `std::process`, FFI and similar.
While checking the claims for this post, I found that `use std::{fs, process};` sailed right
through, because the scan matched `std::fs` as a path but not inside a grouped import. It's
fixed and tested now, and none of the 38 Rust files Claude generated in these experiments used
that form. But a regex scan is a heuristic, not a security boundary. Once loaded, the extension
runs in your process with your privileges, and the sandbox around the build doesn't change that.
(Sending code to a model is opt-in, too: remote providers need `--allow-remote`, and recorded
input values only go into prompts with `--share-inputs`.)

So this is an experiment, not something I'd point at production code. Testing gives evidence on
the inputs it samples, nothing more.

## Sharing optimizations

One thing did surprise me. Once `fetch__all__` had been optimized while profiling the generate
script, a different script that just does `import transformers` used the native for all its
3,412 calls, without ever being profiled. Natives are attached to the library code, not to your
program.

Thousands of people run the same version of `transformers` or `rouge-score`. Why should each of
them pay to rediscover the same optimization? A shared registry of validated natives, for
example on the Hugging Face Hub, keyed by package version and function, could let a local RiT
pull a native, re-validate it on your machine, and use it.

Today's cache is a first step and nothing more. Entries are content-addressed: the key hashes
the function's AST, its dependencies, the constants it reads, the observed signature and a build
fingerprint (RiT version, rustc, PyO3, the runtime crate, the Python ABI). But it also includes
the absolute path of the file, so it's machine-specific. And the hard problems are all open: ABI
and platform compatibility, provenance and signing, the licensing of code derived from someone
else's library, and above all trust. The planted-bug fixture is the uncomfortable part. A native
that misbehaves only on rare inputs passes validation by design, so in a shared registry that
stops being a testing problem and becomes an attack surface. Re-validation alone doesn't solve
that.

## Where this leaves me

On pure-Python hot spots, this works better than I expected, and the agent was more interesting
as an optimizer than as a translator. On real ML programs, the Python overhead mostly lives where
RiT can't go, and evaluation code is where it found something useful.

The next things I'd like to try are supporting methods of simple classes (that Porter stemmer is
taunting me), moving shadow execution to the background so expensive natives get checked
without slowing anything down, replacing cProfile with a sampling profiler, and running a much
bigger generalization test, with millions of fresh inputs per native, to see whether anything
slipped through.

I like writing Python. I like reading Python. I also like fast software. Maybe agents can help
me have all three.

Rust in Time. 🐍🦀

The code, tests, benchmarks and research log are on GitHub: [tarekziade/rit]({{ rit_repo }}).

## Links

- Rust in Time source, tests and benchmarks: [{{ rit_repo }}]({{ rit_repo }})
- Research log with all the raw numbers: [RESEARCH.md]({{ rit_repo }}/blob/main/RESEARCH.md)
- fast-anything: [https://github.com/EL4CTEO/fast-anything](https://github.com/EL4CTEO/fast-anything)
- PyO3: [https://pyo3.rs](https://pyo3.rs)
