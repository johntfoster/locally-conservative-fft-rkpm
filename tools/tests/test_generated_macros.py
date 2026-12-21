from validate_repository import generated_equivalent


def macro(number, name='SensitivityWeakTraceRate'):
    return rf'\providecommand{{\{name}}}{{{number}}}' + '\n'


def test_fitted_rate_compares_at_printed_precision():
    assert generated_equivalent(macro('2.027217907866901'), macro('2.0272179078669033'))
    assert not generated_equivalent(macro('2.024999999999999'), macro('2.025'))


def test_other_macros_and_structure_still_require_exact_match():
    assert not generated_equivalent(macro('1200', 'Iterations'), macro('1201', 'Iterations'))
    assert not generated_equivalent(macro('2.027'), macro('2.027') + '\n')
