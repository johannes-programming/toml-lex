.ONESHELL:
.NOTPARALLEL:
.PHONY: all add amend beautiful beautiful-other beautiful-py beautiful-toml black build canonicalize clean commit commit-version dist echo isort jacobus jacobus-other jacobus-py jacobus-toml logs make-toml-lex py311 py312 py313 py314 py315 pypi pyproject-fmt rebase reset ruff ruff-unsafe test test-version toml-sorted upload version
SHELL := /bin/zsh
.SHELLFLAGS := -ec

all: beautiful
	$(MAKE) commit-version;

add:
	git add -A;

amend: add
	git commit --amend --no-edit;

beautiful: beautiful-other beautiful-py beautiful-toml

beautiful-other: jacobus-other

beautiful-py: jacobus-py ruff

beautiful-toml: canonicalize toml-sorted pyproject-fmt

black: make-toml-lex
	conda run -n make-toml-lex pip install 'black<26,>=24.5' >/dev/null;
	conda run -n make-toml-lex black --line-length=79 . ;

build: beautiful make-toml-lex
	conda run -n make-toml-lex pip install 'build<2,>=1.3' >/dev/null;
	conda run -n make-toml-lex python -m build >/dev/null;

canonicalize: make-toml-lex
	conda run -n make-toml-lex pip install -e make/toml-utils >/dev/null;
	conda run -n make-toml-lex python -m toml_utils canonicalize -- '**/pyproject.toml' ;

clean:
	rm -fr 'dist/';
	rm -fr 'logs/';

commit: add
	git commit --allow-empty $(PARAMS);

commit-version: add make-toml-lex
	conda run -n make-toml-lex pip install -e make/toml-utils >/dev/null;
	git commit --allow-empty "$$(conda run -n make-toml-lex python -m toml_utils get @make/toml-get.txt)";

dist: clean build

echo:
	echo $(PARAMS);

isort: make-toml-lex
	conda run -n make-toml-lex pip install 'isort<7,>=6.0' >/dev/null;
	conda run -n make-toml-lex isort . ;

jacobus: jacobus-other jacobus-py jacobus-toml

jacobus-other: make-toml-lex
	conda run -n make-toml-lex pip install 'jacobus<3,>=2.5' >/dev/null;
	conda run -n make-toml-lex python -m jacobus @make/jacobus-double.txt;
	conda run -n make-toml-lex python -m jacobus @make/jacobus-empty.txt;
	cat make/manifest.txt >> MANIFEST.in;
	conda run -n make-toml-lex python -m jacobus @make/jacobus-sort.txt;
	conda run -n make-toml-lex python -m jacobus @make/jacobus-other-indent.txt;

jacobus-py: make-toml-lex
	conda run -n make-toml-lex pip install 'jacobus<3,>=2.5' >/dev/null;
	conda run -n make-toml-lex python -m jacobus @make/jacobus-py.txt;

jacobus-toml: make-toml-lex
	conda run -n make-toml-lex pip install 'jacobus<3,>=2.5' >/dev/null;
	conda run -n make-toml-lex python -m jacobus @make/jacobus-toml.txt;

logs:
	mkdir -p logs/;

make-toml-lex:
	conda run -n base python make/env.py --python=3.11 -- make-toml-lex;

py311:
	conda run -n base python make/env.py --python=3.11 -- py311;

py312:
	conda run -n base python make/env.py --python=3.12 -- py312;

py313:
	conda run -n base python make/env.py --python=3.13 -- py313;

py314:
	conda run -n base python make/env.py --python=3.14 -- py314;

py315:
	conda run -n base python make/env.py --python=3.15 -- py315;

pypi: dist
	$(MAKE) upload;

pyproject-fmt: logs make-toml-lex
	conda run -n make-toml-lex pip install "filelisting<3,>=2.0";
	conda run -n make-toml-lex pip install "pyproject-fmt<3,>=2.30";
	conda run -n make-toml-lex filelisting -- '**/pyproject.toml' >logs/pyproject.txt;
	conda run -n make-toml-lex pyproject-fmt -- $${(f)"$$(<logs/pyproject.txt)"} >logs/pyproject-fmt.out.txt 2>logs/pyproject-fmt.err.txt || conda run -n make-toml-lex pyproject-fmt --check -- $${(f)"$$(<logs/pyproject.txt)"};

rebase:
	git rebase --empty=drop --interactive $(PARAMS);

reset:
	git reset HEAD~1;

ruff: make-toml-lex logs
	conda run -n make-toml-lex python -m pip install "ruff<1,>=0.17";
	conda run -n make-toml-lex ruff check --fix --exit-zero . >/dev/null 2>/dev/null || true;
	conda run -n make-toml-lex ruff format . >/dev/null 2>/dev/null || true;

ruff-unsafe: make-toml-lex
	conda run -n make-toml-lex ruff check --fix --unsafe-fixes .;

test: IGNORE_FAILURE := || true
test-version: IGNORE_FAILURE :=

test test-version: dist make-toml-lex logs
	conda run -n make-toml-lex python -m pip install "ruff<1,>=0.17";
	conda run -n make-toml-lex ruff check --no-fix . >logs/ruff-check.out.txt 2>logs/ruff-check.err.txt $(IGNORE_FAILURE);
	conda run -n make-toml-lex ruff format --check . >logs/ruff-format.out.txt 2>logs/ruff-format.err.txt $(IGNORE_FAILURE);
	conda run -n make-toml-lex pip install "style-checker<0.3,>=0.2.46";
	conda run -n make-toml-lex python -m style_checker -- "**/*.py" > logs/style.out.txt 2> logs/style.err.txt $(IGNORE_FAILURE);
	conda run -n base python make/env.py --python=3.11 --recreate -- mypy-toml-lex >/dev/null;
	conda run -n mypy-toml-lex pip install dist/*.tar.gz >/dev/null;
	conda run -n mypy-toml-lex python run_introspection.py > logs/introspection.out.txt 2> logs/introspection.err.txt $(IGNORE_FAILURE);
	conda run -n mypy-toml-lex pip install "mypy<3,>=2.4" >/dev/null;
	conda run -n mypy-toml-lex python -m mypy --strict -p toml_lex > logs/mypy-pkg.out.txt 2> logs/mypy-pkg.err.txt $(IGNORE_FAILURE);
	conda run -n mypy-toml-lex python -m mypy --exclude build --exclude dist --exclude make --strict . > logs/mypy-dir.out.txt 2> logs/mypy-dir.err.txt $(IGNORE_FAILURE);
	conda run -n make-toml-lex pip install "mypy<3,>=2.4" >/dev/null;
	conda run -n make-toml-lex python -m mypy --strict -- make > logs/mypy-make.out.txt 2> logs/mypy-make.err.txt $(IGNORE_FAILURE);
	conda run -n base python make/env.py --python=3.11 --recreate tests-toml-lex >/dev/null;
	conda run -n tests-toml-lex pip install dist/*.tar.gz >/dev/null;
	conda run -n tests-toml-lex python run_tests.py > logs/tests.out.txt 2> logs/tests.err.txt $(IGNORE_FAILURE);

toml-sorted: make-toml-lex
	conda run -n make-toml-lex pip install -e make/toml-utils >/dev/null;
	conda run -n make-toml-lex python -m toml_utils sort @make/toml-sorted-all.txt;
	conda run -n make-toml-lex python -m toml_utils sort @make/toml-sorted-pyproject.txt;

upload: make-toml-lex
	conda run -n make-toml-lex pip install 'twine<7,>=5.2' >/dev/null;
	conda run -n make-toml-lex twine upload 'dist/*';

version:
	$(MAKE) test-version;
	$(MAKE) commit-version;
	$(MAKE) upload;
