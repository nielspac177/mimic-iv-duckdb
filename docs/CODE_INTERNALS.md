# The code, explained from scratch

This is a line-by-line teaching walkthrough of the loader in this repository. It
assumes you have never written Python. By the end you should be able to open any
file here and understand what each line does and why.

We learn the language by reading the real code, introducing each idea the first
time it appears. The code loads a medical database (MIMIC-IV) into DuckDB, but you
need no medical or database background to follow along. If you already know
Python and just want to check the loader is sound, you can also read this top to
bottom as a guided code review.

Throughout, lines starting with `#` are comments: notes for humans that the
computer ignores.

---

## Chapter 0. What this program does, and how to run it

The job is simple to state. MIMIC-IV arrives as a pile of compressed spreadsheet
files (`*.csv.gz`) in two folders, `hosp/` and `icu/`. We want all of them loaded
into one database file so they can be queried quickly with SQL. That is the whole
purpose.

You run it from a terminal:

```bash
python build_mimic_duckdb.py /path/to/mimiciv/3.1 /path/to/output/mimic4.db
```

The first path is where the CSV files live, the second is the database file to
create. Everything below is how that one command works on the inside.

---

## Chapter 1. How the code is organized

Real projects do not put everything in one file. This one is a **package**: a
folder of related Python files that work together. The layout is:

```
src/mimic_duckdb/
    __init__.py
    loader.py
    verify.py
    cli.py
```

A folder becomes a package when it contains a file named `__init__.py`. That file
runs when someone first imports the package, and its usual job is to decide what
the package shows to the outside world. Ours starts like this:

```python
from .loader import (
    FORCE_VARCHAR,
    MODULES,
    InvalidIdentifierError,
    ...
    load_database,
    ...
)
```

`from .loader import ...` means "reach into the `loader` file in this same package
and bring these names out here." The dot before `loader` means "in this package."
After this, someone can write `from mimic_duckdb import load_database` without
knowing which file it actually lives in.

At the bottom of `__init__.py`:

```python
__all__ = ["MODULES", "FORCE_VARCHAR", ..., "summarize"]
__version__ = "0.1.0"
```

`__all__` is a list of the names that are meant to be public. Anything not in it
is an internal detail that could change. It is a promise to whoever uses the
package: these are the parts you can rely on. `__version__` is just the package's
version number, stored as a string.

The first real line of most files is:

```python
from __future__ import annotations
```

This is a compatibility switch. It lets us write modern type hints (which you will
meet in Chapter 3) while still running on older Python versions. You can treat it
as boilerplate that belongs at the top.

---

## Chapter 2. The project's settled facts

Open `loader.py`. Near the top, before any logic, are the facts the rest of the
file depends on.

```python
MODULES: dict[str, str] = {"hosp": "mimiciv_hosp", "icu": "mimiciv_icu"}
```

This creates a **variable** named `MODULES`. The `=` means "is set to." The curly
braces make a **dictionary**, which stores pairs: a key on the left of each colon,
a value on the right. This dictionary says the folder `"hosp"` maps to a database
schema called `"mimiciv_hosp"`, and `"icu"` maps to `"mimiciv_icu"`. A schema is
just a named group of tables inside the database. Later the code will loop over
these pairs to know which folder feeds which schema.

The `: dict[str, str]` part is a **type hint**. It tells a reader (and tools) that
this is a dictionary whose keys and values are both strings (`str`). Python does
not enforce it; it is documentation that travels with the code.

```python
FORCE_VARCHAR: tuple[str, ...] = ("icd_code", "hcpcs_cd", "drg_code")
```

This is a **tuple**, written with parentheses. A tuple is like a list but cannot
be changed after it is made, which suits a fixed setting like this. It names the
three columns that must be stored as text. The reason is real: a code like `0413`
would, if treated as a number, become `413` and lose its leading zero. The hint
`tuple[str, ...]` means "a tuple of strings of any length."

```python
_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
```

This prepares a **regular expression**, a pattern for matching text. `re.compile`
takes the pattern and builds a reusable matcher stored in `_IDENTIFIER`. The
leading underscore in the name is a convention meaning "private, internal to this
file." We will use this pattern in the next chapter; for now, know that it
describes the shape of a safe name: a letter or underscore, then any letters,
digits, or underscores. The `r` before the quotes marks a **raw string**, which
keeps backslashes literal so the pattern reads as written.

---

## Chapter 3. A function that refuses bad input

The first piece of logic guards the database against dangerous names.

```python
class InvalidIdentifierError(ValueError):
    """Raised when a schema or table name is not a safe SQL identifier."""
```

This defines a new kind of **error**. `class` introduces a new type; this one is a
specialized `ValueError` (a built-in error for bad values). Giving it its own name
lets calling code recognize this exact problem. The triple-quoted line under it is
a **docstring**, documentation attached to the class.

```python
def safe_identifier(name: str) -> str:
    if not _IDENTIFIER.match(name):
        raise InvalidIdentifierError(f"unsafe SQL identifier: {name!r}")
    return name
```

`def` defines a **function**, a named piece of logic you can reuse. This one is
called `safe_identifier`, takes one input `name` (hinted as a string), and the
`-> str` says it gives back a string.

`_IDENTIFIER.match(name)` checks the name against the pattern from Chapter 2. It
returns a match if the name fits and nothing (a value Python treats as false) if
it does not. `if not ...` therefore means "if the name does **not** match." In
that case we `raise` the error, which stops the function immediately and signals
that something is wrong. The `f"...{name!r}"` is an **f-string**: the `f` turns on
substitution, and `{name!r}` drops in the name shown with quotes, which makes a
bad value obvious in the message.

If the name is fine, the last line returns it unchanged. So the function either
hands back a name it has vouched for, or it stops the program. This matters
because table names come from file names on disk, and this is what stops a
strangely named file from smuggling text into a SQL command.

---

## Chapter 4. Two small helpers: naming and finding files

```python
def table_name(path: Path) -> str:
    return path.name[: -len(".csv.gz")] if path.name.endswith(".csv.gz") else path.stem
```

This turns a file path into a table name. `path` is a `Path` object (more on those
soon); `path.name` is just the file name, like `"diagnoses_icd.csv.gz"`.

Read the body as a sentence. If the name ends with `.csv.gz`, take the name with
that suffix chopped off the end; otherwise fall back to `path.stem` (the name
without its last extension). The chopping uses **slicing**: `path.name[: -len(".csv.gz")]`
means "the characters from the start up to seven from the end," since `.csv.gz` is
seven characters. The result is `"diagnoses_icd"`.

```python
def discover_csv_files(root: Path, module: str) -> list[Path]:
    mod_dir = Path(root) / module
    if not mod_dir.is_dir():
        return []
    return sorted(p for p in mod_dir.glob("*.csv.gz") if not p.name.startswith("._"))
```

This finds the data files in one folder. `Path(root) / module` builds a folder
path; for `Path` objects the `/` joins paths rather than dividing, so this is
`root/hosp` or `root/icu`. If that folder does not exist, `return []` hands back an
empty list and stops.

The last line is dense, so take it in pieces. `mod_dir.glob("*.csv.gz")` finds
every file whose name ends in `.csv.gz` (the `*` means "anything"). The part
`p for p in ... if not p.name.startswith("._")` is a **generator expression**: it
walks those files one by one, calling each `p`, and keeps only the ones whose name
does not start with `._`. Those `._` files are invisible macOS sidecar files we
must skip. Wrapping the whole thing in `sorted(...)` returns the surviving files in
a predictable alphabetical order. Sorting matters for reproducibility: the build
processes files in the same order every time.

---

## Chapter 5. Reading a header, and matching it against the rules

```python
def read_header_columns(path: Path) -> list[str]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        header = f.readline().strip()
    return [c.strip() for c in header.split(",")]
```

The data files are gzip-compressed, so we cannot just open them as plain text.
`gzip.open(path, "rt", ...)` opens the compressed file and decompresses it on the
fly; `"rt"` means "read, as text."

The `with ... as f:` is a **context manager**. It opens the file, gives it to us as
`f`, and guarantees the file is closed again when the indented block ends, even if
something goes wrong. This is the standard, safe way to handle files in Python.

Inside, `f.readline()` reads just the first line (the header row of column names),
and `.strip()` removes the trailing newline and any stray spaces. We only need the
first line, so we read one line and stop.

The return line is a **list comprehension**: `[c.strip() for c in header.split(",")]`.
`header.split(",")` breaks the header string into a list at each comma, and the
comprehension trims spaces from each piece. The result is a clean list of column
names like `["subject_id", "hadm_id", "icd_code"]`.

```python
def applicable_varchar(columns, force_varchar=FORCE_VARCHAR):
    cols = set(columns)
    return [c for c in force_varchar if c in cols]
```

This decides which of our force-to-text columns actually appear in a given file.
`set(columns)` turns the list of column names into a **set**, a collection with no
duplicates that can answer "is this in here?" very quickly. Then the comprehension
keeps each forced column `c` only if `c in cols`. So for a file that has `icd_code`
but not `hcpcs_cd` or `drg_code`, this returns just `["icd_code"]`.

This small function exists because of a real failure. DuckDB refuses to force a
column to text if that column is not in the file, and most tables lack two of the
three. Filtering first is what lets the same code load every table without
tripping.

---

## Chapter 6. Building a SQL command as text

The database is driven by SQL, a language for querying tables. This function
writes one SQL statement as a string, which we will later hand to the database.

```python
def build_load_sql(schema, table, path, force_varchar=FORCE_VARCHAR):
    safe_identifier(schema)
    safe_identifier(table)
    forced = list(force_varchar)
    types_clause = ""
    if forced:
        pairs = ", ".join("'%s': 'VARCHAR'" % c for c in forced)
        types_clause = "types={%s}, " % pairs
    return (
        f"CREATE OR REPLACE TABLE {schema}.{table} AS "
        f"SELECT * FROM read_csv_auto('{Path(path).as_posix()}', "
        f"compression='gzip', sample_size=-1, {types_clause}"
        f"union_by_name=true, ignore_errors=false)"
    )
```

The first two lines call `safe_identifier` on the schema and table names. Their
return values are ignored here; the point is the side effect. If either name is
unsafe, `safe_identifier` raises and this function never builds any SQL. Validation
happens before construction, on purpose.

`forced = list(force_varchar)` makes a concrete list from whatever was passed.
`if forced:` is true only when that list has something in it; an empty list counts
as false. So when there are no code columns to force, we skip the whole block and
`types_clause` stays an empty string.

When there are columns, `", ".join("'%s': 'VARCHAR'" % c for c in forced)` builds
text like `'icd_code': 'VARCHAR'`. The `"...%s..." % c` is an older style of
inserting a value into a string, where `%s` is the slot. We use it here instead of
nesting one f-string inside another, because nested f-strings are not allowed on
older Python versions and this reads more cleanly anyway.

The `return` assembles the final statement from several f-string pieces sitting
next to each other; Python joins adjacent string literals automatically.
Translated to plain English, the statement says: create a table named
`schema.table`, filling it by reading every row from this gzip CSV file, treating
the listed columns as text, and scanning the whole file to infer the other types.
`Path(path).as_posix()` writes the file path with forward slashes so it is valid
inside the SQL string on any system.

Notice this function only **builds** the command. It does not run it. That
separation is deliberate: because it just returns a string, a test can check the
string is correct without ever touching a database.

---

## Chapter 7. The function that runs the whole build

```python
def load_database(root, out_db, modules=MODULES, connect=duckdb.connect, log=print):
    root, out_db = Path(root), Path(out_db)
    out_db.parent.mkdir(parents=True, exist_ok=True)
    con = connect(str(out_db))
    counts = {}
    try:
        for module, schema in modules.items():
            files = discover_csv_files(root, module)
            if not files:
                continue
            con.execute(f"CREATE SCHEMA IF NOT EXISTS {safe_identifier(schema)}")
            for f in files:
                table = table_name(f)
                forced = applicable_varchar(read_header_columns(f))
                con.execute(build_load_sql(schema, table, f, force_varchar=forced))
                n = con.execute(f"SELECT count(*) FROM {schema}.{table}").fetchone()[0]
                counts[f"{schema}.{table}"] = n
                log(f"  {schema}.{table:<22} {n:>12,} rows")
    finally:
        con.close()
    return counts
```

This is where the helpers from earlier chapters come together. It takes a few
inputs with **default values**: `modules=MODULES` means "use `MODULES` unless the
caller passes something else." Two defaults are worth noticing. `connect=duckdb.connect`
lets a test pass its own database connection instead of the real one, a technique
called **dependency injection** that makes the function testable in isolation.
`log=print` means progress lines are printed by default, but a test can pass a
function that prints nothing to keep its output quiet.

`out_db.parent.mkdir(parents=True, exist_ok=True)` makes sure the output folder
exists, creating parent folders as needed and not complaining if it is already
there. `con = connect(...)` opens the database.

The `try: ... finally: con.close()` is important. Whatever happens inside the
`try` block, the `finally` block runs afterward, so the database connection is
always closed, even if a file is malformed and raises partway through. Leaving
connections open is a common source of subtle bugs; this structure prevents it.

`for module, schema in modules.items():` loops over the dictionary from Chapter 2,
unpacking each pair into `module` (the folder) and `schema` (the database schema).
For each, it finds the files, skips the folder if there are none, and creates the
schema. The inner `for f in files:` loop then handles one file at a time: work out
the table name, read its header and decide which columns to force to text, run the
load statement, count the rows that landed, and record that count.

`counts[f"{schema}.{table}"] = n` stores the row count under a key like
`"mimiciv_hosp.patients"`. After every file is loaded, `return counts` hands back
the full tally, which is both a useful summary and exactly what the tests check.

The little format codes in the log line are cosmetic: `{table:<22}` left-aligns
the table name in a 22-character column, and `{n:>12,}` right-aligns the number in
12 characters with thousands separators, so the output lines up in neat columns.

---

## Chapter 8. The command line

`cli.py` connects the terminal command to the function above.

```python
def build_main(argv=None):
    p = argparse.ArgumentParser(description="Build a DuckDB database from MIMIC-IV v3.1 CSVs.")
    p.add_argument("root", nargs="?", default=os.environ.get("MIMIC_ROOT"), help="...")
    p.add_argument("out", nargs="?", default=os.environ.get("MIMIC_DB", "mimic4.db"), help="...")
    args = p.parse_args(argv)
    if not args.root or not Path(args.root).exists():
        p.error("pass the MIMIC-IV root as the first argument, or set MIMIC_ROOT")
    counts = load_database(Path(args.root), Path(args.out))
    print(f"\nDone. Wrote {args.out} with {len(counts)} tables.")
    return 0
```

`argparse` is Python's standard tool for reading command-line arguments.
`ArgumentParser` sets up a parser, and each `add_argument` declares one input.
`nargs="?"` makes an argument optional, and `default=os.environ.get("MIMIC_ROOT")`
falls back to an **environment variable**, a setting from your shell, when the
argument is left off. So you can pass the path on the command line or set
`MIMIC_ROOT` once.

`p.parse_args(argv)` reads the inputs and returns them in `args`. The `if` check
stops early with a clear message if no valid data path was given. Then it calls
`load_database` and prints a short summary. Returning `0` is the conventional way a
program reports success to the operating system; a non-zero number would signal
failure.

---

## Chapter 9. How we test it without any real data

MIMIC-IV cannot be shared, so the tests cannot use it. Instead they build a tiny
fake version. In `tests/conftest.py`:

```python
@pytest.fixture
def mini_mimic(tmp_path):
    root = tmp_path / "mimiciv" / "3.1"
    _write_gz(root / "hosp" / "diagnoses_icd.csv.gz",
              "subject_id,hadm_id,seq_num,icd_code,icd_version\n"
              "1,10,1,G40909,10\n1,10,2,0413,9\n2,20,1,F329,10\n")
    ...
    return root
```

A **fixture** is reusable setup that tests can ask for by name. `tmp_path` is a
throwaway folder pytest creates fresh for each test, so tests never collide or
leave mess behind. This fixture writes a handful of rows into gzip files shaped
exactly like the real MIMIC files, including a code with a leading zero (`0413`) so
we can check it survives. It then returns the root folder.

A test that uses it reads almost like a sentence:

```python
def test_load_database_preserves_leading_zero_icd_code(mini_mimic, tmp_path):
    load_database(mini_mimic, tmp_path / "m.db", log=lambda _m: None)
    con = duckdb.connect(str(tmp_path / "m.db"), read_only=True)
    codes = {r[0] for r in con.execute("SELECT icd_code FROM mimiciv_hosp.diagnoses_icd").fetchall()}
    assert "0413" in codes
```

The test asks for the `mini_mimic` fixture by listing it as a parameter, runs the
real build against it (passing `log=lambda _m: None`, a do-nothing function, to
stay quiet), then queries the result and **asserts** that `0413` is present. An
`assert` says "this must be true"; if it is not, the test fails and tells you. This
test describes a behavior we care about, not how the code achieves it, which means
it keeps working even if the loader is rewritten inside.

This is the payoff of all the small functions from earlier chapters. Because the
logic is split into pieces that each do one thing, and because `load_database`
accepts an injectable connection, the whole build can be exercised on fake data in
a fraction of a second, with no special access required.

---

## Chapter 10. Where to go next

You have now read a complete, working Python package: how it is organized, how it
guards its inputs, how it reads files and builds commands, how it runs the whole
job, how it is driven from the command line, and how it is tested. Those are the
same building blocks you will find in almost any Python codebase.

If you want to keep learning, the official Python tutorial covers the language
itself, and the DuckDB documentation explains the SQL this loader generates. But
the most useful next step is to open `loader.py` and read it straight through. You
will recognize every line.
