# Reuse root configuration when latexmk is launched beside the source.
do '../.latexmkrc' or die "Cannot load repository .latexmkrc: $@ $!";

# Keep BibTeX beside the manuscript so its relative bibliography path resolves.
$bibtex_fudge = 0;
