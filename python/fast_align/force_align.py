#!/usr/bin/env python

import os
import shutil
import subprocess
import sys
import tempfile
import threading

# Simplified, non-threadsafe version for force_align.py
# Use the version in realtime for development


def _resolve_tool(name):
    """Locate fast_align / atools next to this module (CMake build) or on PATH (pip install)."""
    pkg_dir = os.path.dirname(os.path.abspath(__file__))
    local = os.path.join(pkg_dir, name)
    if os.path.isfile(local):
        return local
    if sys.platform == 'win32':
        local_exe = os.path.join(pkg_dir, name + '.exe')
        if os.path.isfile(local_exe):
            return local_exe
    resolved = shutil.which(name)
    if resolved:
        return resolved
    raise FileNotFoundError(
        "Could not find {!r} executable; install the fast-align package or build it with CMake.".format(
            name
        )
    )


class Aligner:

    def __init__(self, fwd_params, fwd_err, rev_params, rev_err, heuristic='grow-diag-final-and'):

        fast_align = _resolve_tool('fast_align')
        atools = _resolve_tool('atools')

        (fwd_T, fwd_m) = self.read_err(fwd_err)
        (rev_T, rev_m) = self.read_err(rev_err)

        fwd_cmd = [fast_align, '-i', '-', '-d', '-T', fwd_T, '-m', fwd_m, '-f', fwd_params]
        rev_cmd = [fast_align, '-i', '-', '-d', '-T', rev_T, '-m', rev_m, '-f', rev_params, '-r']
        tools_cmd = [atools, '-i', '-', '-j', '-', '-c', heuristic]

        self.fwd_align = popen_io(fwd_cmd)
        self.rev_align = popen_io(rev_cmd)
        self.tools = popen_io(tools_cmd)

    def align(self, line):
        self.fwd_align.stdin.write('{}\n'.format(line))
        self.rev_align.stdin.write('{}\n'.format(line))
        # f words ||| e words ||| links ||| score
        fwd_line = self.fwd_align.stdout.readline().split('|||')[2].strip()
        rev_line = self.rev_align.stdout.readline().split('|||')[2].strip()
        self.tools.stdin.write('{}\n'.format(fwd_line))
        self.tools.stdin.write('{}\n'.format(rev_line))
        al_line = self.tools.stdout.readline().strip()
        return al_line

    def close(self):
        self.fwd_align.stdin.close()
        self.fwd_align.wait()
        self.rev_align.stdin.close()
        self.rev_align.wait()
        self.tools.stdin.close()
        self.tools.wait()

    def read_err(self, err):
        (T, m) = ('', '')
        for line in open(err):
            # expected target length = source length * N
            if 'expected target length' in line:
                m = line.split()[-1]
            # final tension: N
            elif 'final tension' in line:
                T = line.split()[-1]
        return (T, m)

def popen_io(cmd):
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=1, universal_newlines=True)
    def consume(s):
        for _ in s:
            pass
    threading.Thread(target=consume, args=(p.stderr,)).start()
    return p


def train(
    corpus_path,
    fwd_params='fwd_params',
    fwd_err='fwd_err',
    rev_params='rev_params',
    rev_err='rev_err',
):
    """Run fast_align training on a parallel corpus (source ||| target per line), forward then reverse.

    This matches the first step documented in main(): write asymmetric model parameters
    and log/diagnostics for each direction. Corpus alignments from ``-o`` are written to
    temporary files and removed; use the returned paths with :class:`Aligner` for
    force-alignment of new sentences.

    Args:
        corpus_path: Path to the tokenized parallel corpus file.
        fwd_params, fwd_err: Output paths for the forward (source-primary) run.
        rev_params, rev_err: Output paths for the reverse run.

    Returns:
        dict with keys ``fwd_params``, ``fwd_err``, ``rev_params``, ``rev_err`` mapping to
        the paths used (same as the arguments).
    """
    fast_align = _resolve_tool('fast_align')
    corpus_path = os.path.abspath(corpus_path)
    if not os.path.isfile(corpus_path):
        raise FileNotFoundError('corpus not found: {!r}'.format(corpus_path))

    paths = {
        'fwd_params': fwd_params,
        'fwd_err': fwd_err,
        'rev_params': rev_params,
        'rev_err': rev_err,
    }
    for path in paths.values():
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)

    def run_one(args, err_path):
        fd, align_tmp = tempfile.mkstemp(prefix='fast_align_', suffix='.align')
        os.close(fd)
        try:
            with open(align_tmp, 'wb') as align_out, open(err_path, 'w') as err_out:
                subprocess.run(
                    args,
                    stdin=subprocess.DEVNULL,
                    stdout=align_out,
                    stderr=err_out,
                    check=True,
                )
        finally:
            try:
                os.unlink(align_tmp)
            except OSError:
                pass

    run_one(
        [fast_align, '-i', corpus_path, '-d', '-v', '-o', '-p', fwd_params],
        fwd_err,
    )
    run_one(
        [fast_align, '-i', corpus_path, '-r', '-d', '-v', '-o', '-p', rev_params],
        rev_err,
    )
    return paths


def main():

    if len(sys.argv[1:]) < 4:
        sys.stderr.write('run:\n')
        sys.stderr.write('  fast_align -i corpus.f-e -d -v -o -p fwd_params >fwd_align 2>fwd_err\n')
        sys.stderr.write('  fast_align -i corpus.f-e -r -d -v -o -p rev_params >rev_align 2>rev_err\n')
        sys.stderr.write('\n')
        sys.stderr.write('then run:\n')
        sys.stderr.write('  {} fwd_params fwd_err rev_params rev_err [heuristic] <in.f-e >out.f-e.gdfa\n'.format(sys.argv[0]))
        sys.stderr.write('\n')
        sys.stderr.write('where heuristic is one of: (intersect union grow-diag grow-diag-final grow-diag-final-and) default=grow-diag-final-and\n')
        sys.exit(2)

    aligner = Aligner(*sys.argv[1:])

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        sys.stdout.write('{}\n'.format(aligner.align(line.strip())))
        sys.stdout.flush()

    aligner.close()

if __name__ == '__main__':
    main()
