"""v0.8.1 renderer compatibility for this paper's TeX input wrappers.

Opt in with PYTHONPATH=<repo>/site/compat when invoking the shared site tools.
This changes only the renderer's in-memory interpretation, never paper sources
or the pinned workflow. Remove when upstream understands conditional inputs
and suffix-adding figure wrappers. See SITE_GOAL.md for the upstream issues.
"""
from pathlib import Path
import re
import sys

_root = Path(__file__).resolve().parents[2]
_tools = _root / '.agent/shared/tools/preprint_site'
if Path(sys.argv[0]).resolve().parent == _tools.resolve():
    sys.path.insert(0, str(_tools))
    import siteconfig

    _expand = siteconfig.expand_input_macros

    _scalars = dict(re.findall(r'\\providecommand\{\\(\w+)\}\{([^{}]*)\}',
                               (_root / 'paper/generated/results_macros.tex').read_text()))

    def math_values(match):
        # tex4ht preserves math verbatim, including numeric macros that MathJax
        # does not know. Expand only inside math, leaving TeX definitions alone.
        chunk = match[0]
        chunk = re.sub(r'\\([A-Za-z]+)(?![A-Za-z])',
                       lambda m: _scalars.get(m[1], m[0]), chunk)
        def number(m):
            value = format(float(m[1]), '.3g')  # paper's siunitx figures=3
            if 'e' in value:
                mantissa, exponent = value.split('e')
                return mantissa + r'\times 10^{' + str(int(exponent)) + '}'
            return value
        return re.sub(r'\\num\{([+\-0-9.eE]+)\}', number, chunk)

    def expand_input_macros(text):
        # The traversal is lexical: it sees both \IfFileExists alternatives.
        # Both alternatives refer to the same generated file in this repo.
        text = text.replace(r'\input{generated/results_macros.tex}',
                            r'\input{paper/generated/results_macros.tex}')
        # Unlike input_macros, figureimport adds a .pgf suffix to its argument.
        text = re.sub(r'\\figureimport\{([^}#]+)\}',
                      lambda m: r'\import{figures/}{' + m[1] + '.pgf}', text)
        # TeX Live 2022 tex4ht cannot collect this macro-expanded siunitx
        # S table. Keep the same siunitx numeric formatting in ordinary r cells.
        text = re.sub(r'S\[[^\]]*\]', 'r', text)
        if r'\providecommand{\FFTTimingTableRows}' in text:
            options = {0: 'round-mode=none', 3: 'exponent-mode=scientific',
                       4: 'exponent-mode=scientific', 5: '',
                       6: 'exponent-mode=scientific', 7: 'exponent-mode=scientific'}
            rows = []
            for row in text.splitlines(keepends=True):
                if ' & ' in row:
                    cells = row.split(' & ')
                    for column, opts in options.items():
                        # Preserve every recorded digit; siunitx does formatting.
                        cells[column] = re.sub(r'(?<![\w.])-?\d+(?:\.\d+)?(?:e[+-]?\d+)?',
                            lambda m: r'\num[' + opts + ']{' + m[0] + '}', cells[column])
                    row = ' & '.join(cells)
                rows.append(row)
            text = ''.join(rows)
        text = re.sub(r'\\begin\{(equation\*?|align\*?|gather\*?|multline\*?)\}.*?\\end\{\1\}|\$[^$]*\$|\\\[.*?\\\]',
                      math_values, text, flags=re.S)
        # natbib on this tex4ht version emits bare bibliography links. Supply
        # the citation container expected by the shared popup code.
        text = re.sub(r'\\cite(?:t|p|author|year)?(?:\[[^\]]*\]){0,2}\{[^{}]*\}',
                      lambda m: r'\HCode{<span class="cite">}' + m[0] + r'\HCode{</span>}', text)
        return _expand(text)

    siteconfig.expand_input_macros = expand_input_macros
