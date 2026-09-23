import cmd
import os
import pickle

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.shortcuts.prompt import CompleteStyle

from shell_aesthetics import intro as _intro, Colors, cprint, prompt as _PROMPT, style as _STYLE
import context
from context import ALGORITHMS, GRAPHS, EXPERIMENTS, SAVES_DIR, namespace as _namespace, CommandLexer, CmdCompleter

_HISTORY = os.path.expanduser('~/.zoe_quantum_history')


class QuantumZoeShell(cmd.Cmd):
    intro  = _intro
    prompt = '>>> '

    def __init__(self):
        super().__init__()
        self._session = None
        self._list_saved_db()

    def _list_saved_db(self):
        if not SAVES_DIR.exists() or not any(SAVES_DIR.glob('*.pkl')):
            cprint([(Colors.RED, '  (no saved variables)')])
            return
        names = sorted(p.stem for p in SAVES_DIR.glob('*.pkl'))
        cprint([(Colors.FOREST_GREEN, f'  db: {", ".join(names)}'), ('', ' (use `load <name>` to load)')])

    def cmdloop(self, intro=None):
        self._session = PromptSession(
            history=FileHistory(_HISTORY),
            lexer=CommandLexer(self),
            completer=CmdCompleter(self),
            enable_history_search=True,
            complete_while_typing=False,
            complete_style=CompleteStyle.MULTI_COLUMN,
            style=_STYLE,
        )
        self.preloop()
        print(self.intro)
        while True:
            try:
                line = self._session.prompt(_PROMPT)
                self.onecmd(line)
            except KeyboardInterrupt:
                print()
                continue
            except EOFError:
                print('\nByeeee!')
                break

    def default(self, line):
        try:
            result = eval(line, _namespace)
            if result is not None:
                cprint([(Colors.GREEN, str(result))])
        except SyntaxError:
            try:
                exec(line, _namespace)
            except Exception as e:
                cprint([(Colors.RED, f'{type(e).__name__}: {e}')])
        except Exception as e:
            cprint([(Colors.RED, f'{type(e).__name__}: {e}')])

    def completenames(self, text, *ignored):
        cmds = super().completenames(text, *ignored)
        ns   = [k for k in _namespace if k.startswith(text) and not k.startswith('_') and k not in cmds]
        return cmds + ns

    def completedefault(self, text, *_):
        return [k for k in _namespace if k.startswith(text) and not k.startswith('_')]

    def complete_run(self, text, line, begidx, _):
        if len(line[:begidx].split()) == 1:
            return [k for k in {**ALGORITHMS, **EXPERIMENTS, **GRAPHS} if k.startswith(text)]
        return [k for k in _namespace if k.startswith(text) and not k.startswith('_')]

    def complete_save(self, text, *_):
        return [k for k, v in _namespace.items()
                if k.startswith(text) and not k.startswith('_') and not isinstance(v, type) and not callable(v)]

    def complete_load(self, text, *_):
        names = sorted(p.stem for p in SAVES_DIR.glob('*.pkl')) if SAVES_DIR.exists() else []
        return [n for n in ('all', *names) if n.startswith(text)]

    def complete_unload(self, text, *_):
        available = {p.stem for p in SAVES_DIR.glob('*.pkl')} if SAVES_DIR.exists() else set()
        names = sorted(k for k in _namespace if k in available)
        return [n for n in ('all', *names) if n.startswith(text)]

    # commands

    def do_run(self, line):
        """run <name> key=value [-v] | run <graph> [variable] [o=filename] [p=top-right|bottom-left] [--no-info]  : run an algorithm, an experiment or a grapher"""
        parts = line.split()
        if not parts:
            print(f'Usage: run <name> key=value ...\nAvailable: {", ".join({**ALGORITHMS, **EXPERIMENTS, **GRAPHS})}')
            return
        name, *rest = parts
        grapher = GRAPHS.get(name)
        if grapher is not None:
            self._run_grapher(name, grapher, rest)
            return
        entry = EXPERIMENTS.get(name) or ALGORITHMS.get(name)
        if entry is None:
            all_names = {**ALGORITHMS, **EXPERIMENTS, **GRAPHS}
            cprint([(Colors.RED, f'Unknown "{name}". Try: {", ".join(all_names)}')])
            return
        self._run_algorithm(name, entry, rest)

    def _run_algorithm(self, name, entry, rest):
        import inspect
        verbosity = 2 if '-v' in rest or '--verbose' in rest else 1
        rest = [r for r in rest if r not in ('-v', '--verbose')]
        accepted = inspect.signature(entry.__init__).parameters
        kwargs = {}
        for arg in rest:
            if '=' not in arg:
                cprint([(Colors.RED, f'Bad argument "{arg}". Use key=value format.')])
                return
            key, _, raw = arg.partition('=')
            if key not in accepted:
                cprint([(Colors.RED, f'Unknown param "{key}". Accepted: {", ".join(k for k in accepted if k != "self")}')])
                return
            hint = accepted[key].annotation
            try:
                if hint is float:
                    val = float(raw)
                elif hint is int:
                    val = int(raw)
                else:
                    for cast in (int, float):
                        try:
                            val = cast(raw); break
                        except ValueError:
                            pass
                    else:
                        try:
                            val = eval(raw, _namespace)
                        except NameError:
                            val = raw
                        except Exception as e:
                            cprint([(Colors.RED, f'{type(e).__name__}: {e}')])
                            return
            except ValueError:
                try:
                    val = eval(raw, _namespace)
                except NameError:
                    val = raw
                except Exception as e:
                    cprint([(Colors.RED, f'{type(e).__name__}: {e}')])
                    return
            kwargs[key] = val
        missing = [
            k for k, p in accepted.items()
            if k != 'self'
            and p.default is inspect.Parameter.empty
            and k not in kwargs
        ]
        if missing:
            sig_parts = []
            for k, p in accepted.items():
                if k == 'self':
                    continue
                if p.default is inspect.Parameter.empty:
                    sig_parts.append(f'{k}=<required>')
                else:
                    sig_parts.append(f'{k}={p.default!r}')
            cprint([(Colors.RED, f'Missing required: {", ".join(missing)}')])
            cprint([('', f'Usage: run {name} {" ".join(sig_parts)}')])
            return
        print(f'Running {name}: {", ".join(f"{k}={v}" for k, v in kwargs.items())}...')
        try:
            result = entry(**kwargs).run(verbosity=verbosity)
        except Exception:
            import traceback; traceback.print_exc(); return
        key = f'{name}_history'
        _namespace[key] = result
        _namespace['_last_algo'] = name
        cprint([(Colors.GREEN, f'Saved: {key}')])

    def _run_grapher(self, name, entry, rest):
        """Plot a graph; --no-info keeps the legend box but strips its numeric values; uses last run result if variable omitted."""
        import inspect
        no_info = '--no-info' in rest
        rest = [p for p in rest if p != '--no-info']

        positional = [p for p in rest if '=' not in p]
        kwargs_raw = {k: v for p in rest if '=' in p for k, v in [p.split('=', 1)]}
        output_name = kwargs_raw.get('o') or None

        if positional:
            var = positional[0]
        else:
            graph_var = f'{name}_history'
            last = _namespace.get('_last_algo')
            if graph_var in _namespace:
                var = graph_var
            elif last is not None:
                var = f'{last}_history'
            else:
                cprint([(Colors.RED, 'No variable given and nothing has been run yet.')])
                return
        if var not in _namespace:
            cprint([(Colors.RED, f'Unknown variable "{var}".')])
            return
        params = inspect.signature(entry.__init__).parameters
        extra_kwargs = {}
        if 'show_info' in params:
            extra_kwargs['show_info'] = not no_info
        for key, value in kwargs_raw.items():
            if key != 'o' and key in params:
                extra_kwargs[key] = value
        try:
            entry(_namespace[var], source_name=var, o=output_name, **extra_kwargs).plot()
        except NotImplementedError as e:
            cprint([(Colors.RED, f'{type(e).__name__}: {e}')])
        except Exception:
            import traceback; traceback.print_exc()

    def do_save(self, line):
        """save <name> [<name2> ...]  : save variable(s) from the namespace to .db/"""
        names = line.split()
        if not names:
            cprint([(Colors.RED, 'Usage: save <name> [<name2> ...]')])
            return
        SAVES_DIR.mkdir(parents=True, exist_ok=True)
        saved = []
        for name in names:
            if name not in _namespace:
                cprint([(Colors.RED, f'  [warn] "{name}" is not defined')])
                continue
            try:
                with open(SAVES_DIR / f'{name}.pkl', 'wb') as f:
                    pickle.dump(_namespace[name], f)
                saved.append(name)
            except Exception as e:
                cprint([(Colors.RED, f'  [warn] could not save "{name}": {e}')])
        if saved:
            cprint([(Colors.FOREST_GREEN, f'  saved: {", ".join(saved)}')])

    def do_load(self, line):
        """load <name> [<name2> ...] | load all  : load saved variable(s) from .db/ into the namespace"""
        names = line.split()
        if not names:
            cprint([(Colors.RED, 'Usage: load <name> [<name2> ...] | load all')])
            return
        if not SAVES_DIR.exists():
            cprint([(Colors.RED, '  (no .db directory)')])
            return
        available = {p.stem: p for p in SAVES_DIR.glob('*.pkl')}
        if names == ['all']:
            names = sorted(available)
        loaded = []
        for name in names:
            pkl = available.get(name)
            if pkl is None:
                cprint([(Colors.RED, f'  [warn] no saved variable named "{name}"')])
                continue
            try:
                with open(pkl, 'rb') as f:
                    _namespace[name] = pickle.load(f)
                loaded.append(name)
            except Exception as e:
                cprint([(Colors.RED, f'  [warn] could not load {pkl.name}: {e}')])
        if loaded:
            cprint([(Colors.FOREST_GREEN, f'  loaded: {", ".join(loaded)}')])

    def do_unload(self, line):
        """unload <name> [<name2> ...] | unload all  : remove loaded variable(s) from the namespace (kept on disk)"""
        names = line.split()
        if not names:
            cprint([(Colors.RED, 'Usage: unload <name> [<name2> ...] | unload all')])
            return
        if names == ['all']:
            available = {p.stem for p in SAVES_DIR.glob('*.pkl')} if SAVES_DIR.exists() else set()
            names = [n for n in _namespace if n in available]
        unloaded = []
        for name in names:
            if name in _namespace:
                del _namespace[name]
                unloaded.append(name)
            else:
                cprint([(Colors.RED, f'  [warn] "{name}" is not loaded')])
        if unloaded:
            cprint([(Colors.FOREST_GREEN, f'  unloaded: {", ".join(unloaded)}')])

    def do_ls(self, _):
        """List all available commands."""
        names = [n[3:] for n in dir(self) if n.startswith('do_') and n != 'do_EOF']
        for name in sorted(names):
            doc = (getattr(self, f'do_{name}').__doc__ or '').strip().splitlines()[0]
            cprint([(Colors.GREEN, f'  {name:<20}'), ('', f' {doc}')])

    def do_vars(self, _):
        """List all variables saved to disk (.db/)."""
        if not SAVES_DIR.exists() or not any(SAVES_DIR.glob('*.pkl')):
            cprint([(Colors.RED, '  (no saved variables)')])
            return
        for pkl in sorted(SAVES_DIR.glob('*.pkl')):
            name = pkl.stem
            obj  = _namespace.get(name)
            rep  = repr(obj) if obj is not None else '?'
            cprint([(Colors.GREEN, f'  {name}'), ('', f'  {rep}')])

    def do_reload(self, _):
        """Reload all modules from disk."""
        context.reload_context()
        cprint([(Colors.FOREST_GREEN, '↺')])

    def do_lsload(self, _):
        """List variables available to load from disk (.db/)."""
        self._list_saved_db()

    def do_EOF(self, _):
        print('\nByeeee!')
        return True


if __name__ == '__main__':
    QuantumZoeShell().cmdloop()
