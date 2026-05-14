__This repo is a fork of [https://github.com/clab/fast_align](https://github.com/clab/fast_align).
It wraps the original C++ implementation in a Python package that can be installed with__
```
pip install py-fast-align
```
__See section "Usage with Python" below.__

fast_align
==========

`fast_align` is a simple, fast, unsupervised word aligner.

If you use this software, please cite:
* [Chris Dyer](http://www.cs.cmu.edu/~cdyer), [Victor Chahuneau](http://victor.chahuneau.fr), and [Noah A. Smith](http://www.cs.cmu.edu/~nasmith). (2013). [A Simple, Fast, and Effective Reparameterization of IBM Model 2](http://www.ark.cs.cmu.edu/cdyer/fast_valign.pdf). In *Proc. of NAACL*.

The source code in this repository is provided under the terms of the [Apache License, Version 2.0](http://www.apache.org/licenses/LICENSE-2.0.html).

## Input format

Input to `fast_align` must be tokenized and aligned into parallel sentences. Each line is a source language sentence and its target language translation, separated by a triple pipe symbol with leading and trailing white space (` ||| `). An example 3-sentence German–English parallel corpus is:

    doch jetzt ist der Held gefallen . ||| but now the hero has fallen .
    neue Modelle werden erprobt . ||| new models are being tested .
    doch fehlen uns neue Ressourcen . ||| but we lack new resources .

## Compiling and using `fast_align`

Building `fast_align` requires a modern C++ compiler and the [CMake]() build system. Additionally, the following libraries can be used to obtain better performance

 * OpenMP (included with some compilers, such as GCC)
 * libtcmalloc (part of Google's perftools)
 * libsparsehash

To install these on Ubuntu:
    
    sudo apt-get install libgoogle-perftools-dev libsparsehash-dev

To compile, do the following

    mkdir build
    cd build
    cmake ..
    make

Run `fast_align` to see a list of command line options.

`fast_align` generates *asymmetric* alignments (i.e., by treating either the left or right language in the parallel corpus as primary language being modeled, slightly different alignments will be generated). The usually recommended way to generate *source–target* (left language–right language) alignments is:

    ./fast_align -i text.fr-en -d -o -v > forward.align

The usually recommended way to generate *target–source* alignments is to just add the `-r` (“reverse”) option:

    ./fast_align -i text.fr-en -d -o -v -r > reverse.align

These can be symmetrized using the included `atools` command using a variety of standard symmetrization heuristics, for example:

    ./atools -i forward.align -j reverse.align -c grow-diag-final-and

## Output

`fast_align` produces outputs in the widely-used `i-j` “Pharaoh format,” where a pair `i-j` indicates that the <i>i</i>th word (zero-indexed) of the left language (by convention, the *source* language) is aligned to the <i>j</i>th word of the right sentence (by convention, the *target* language). For example, a good alignment of the above German–English corpus would be:

    0-0 1-1 2-4 3-2 4-3 5-5 6-6
    0-0 1-1 2-2 2-3 3-4 4-5
    0-0 1-2 2-1 3-3 4-4 5-5

## Usage from Python

The `py-fast-align` Python package ships the `fast_align` and `atools` binaries together with a small Python API (`train` and `Aligner`) for training asymmetric models on a parallel corpus and force-aligning new sentence pairs in the same `source ||| target` format as above.

### Installation

```
pip install py-fast-align
```

#### Build package

In the root directory of the repository type:
```
python3 -m pip install --upgrade build
python3 -m build --wheel
```
The wheel ends up under `dist/` (e.g. `dist/fast_align-1.0.0-py3-none-macosx_....whl` on your Mac).

#### Install from a wheel in `dist/`

Build or obtain a wheel, then install the single file whose **platform tag** matches your OS and CPU (wheels are not cross-platform). Typical patterns in the filename:

| Your environment | Look for in the `.whl` name |
|------------------|----------------------------|
| macOS, Apple silicon | `macosx_…_arm64` |
| macOS, Intel | `macosx_…_x86_64` |
| Linux, x86_64 | `manylinux…_x86_64` |
| Linux, ARM64 (aarch64) | `manylinux…_aarch64` |

After a local build, wheels are usually under `dist/`. Install the file you chose (use the real filename on disk):

    pip install dist/fast_align-1.0.0-py3-none-macosx_11_0_arm64.whl

If several wheels are in `dist/`, pick exactly one that matches your platform; `pip` will refuse a mismatched wheel. Wheels produced in CI are often collected as `wheelhouse/*.whl`; you can copy the appropriate file into `dist/` or pass its full path to `pip install`.

### Training with `train`

`fast_align.train` runs `fast_align` twice on the same corpus (forward and reverse), writes the four files needed later by `Aligner` (parameter files plus stderr logs), and discards the large corpus alignment dumps from `-o`.

```python
from fast_align import train

paths = train("parallel.f-e")  # default outputs: fwd_params, fwd_err, rev_params, rev_err

# Or set explicit paths (parent directories are created if needed):
paths = train(
    "parallel.f-e",
    fwd_params="model/fwd_params",
    fwd_err="model/fwd_err",
    rev_params="model/rev_params",
    rev_err="model/rev_err",
)
# paths["fwd_params"], paths["fwd_err"], paths["rev_params"], paths["rev_err"]
```

### Force-aligning a file with `Aligner`

`Aligner` keeps long-lived `fast_align` and `atools` processes open. Construct it with the four paths from training (and optionally a symmetrization heuristic: `intersect`, `union`, `grow-diag`, `grow-diag-final`, or `grow-diag-final-and`, default `grow-diag-final-and`). For each input line in `source ||| target` form, call `align` and write the symmetrized link line to your output file. Call `close()` when finished.

```python
from fast_align import Aligner

aligner = Aligner(
    paths["fwd_params"],
    paths["fwd_err"],
    paths["rev_params"],
    paths["rev_err"],
)

with open("new.f-e") as inf, open("new.f-e.gdfa", "w") as outf:
    for line in inf:
        line = line.strip()
        if not line:
            continue
        outf.write(aligner.align(line) + "\n")

aligner.close()
```

The `force-align` console script installed with the package is a thin wrapper around the same `Aligner` and accepts those four paths (plus an optional heuristic) on the command line.

## Acknowledgements

The development of this software was sponsored in part by the U.S. Army Research Laboratory and the U.S. Army Research Ofﬁce under contract/grant number W911NF-10-1-0533.

