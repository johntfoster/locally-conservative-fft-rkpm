# Anchor outputs to this repository, regardless of the invoking directory.
use Cwd qw(abs_path);
use File::Basename qw(dirname);
my $paper_repository = dirname(abs_path(__FILE__));
$out_dir = "$paper_repository/paper/build";
@default_files = ("$paper_repository/paper/main.tex");
$pdf_mode = 1;
$ENV{'TEXMFVAR'} = "$paper_repository/.agent-runtime/tex-cache/var";
$ENV{'TEXMFCACHE'} = "$paper_repository/.agent-runtime/tex-cache/cache";
# BibTeX runs inside the output directory: resolve both all and ../all.
$ENV{'BIBINPUTS'} = "$paper_repository:$paper_repository/paper:" . ($ENV{'BIBINPUTS'} // '');
