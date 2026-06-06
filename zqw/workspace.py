import cmd
import os
import threading
import time

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.shortcuts.prompt import CompleteStyle

from shell_aesthetics import intro as _intro, Colors, cprint, prompt as _PROMPT, style as _STYLE
import context
from context import ALGORITHMS, GRAPHS, EXPERIMENTS, namespace as _namespace, CommandLexer, CmdCompleter

_HISTORY = os.path.expanduser('~/.zoe_quantum_history')


class QuantumZoeShell(cmd.Cmd):
    intro  = _intro
    prompt = '>>> '

    def __init__(self):
        super().__init__()
        self._session = None
        self._reload_pending = False
        self._start_watcher()

    def _start_watcher(self):
        root = os.path.dirname(os.path.abspath(__file__))
        watch_dirs = [os.path.join(root, d) for d in ('algorithms', 'graphs', 'experiments', 'noise')]

        def _mtimes():
            result = {}
            for d in watch_dirs:
                for dirpath, _, files in os.walk(d):
                    if '__pycache__' in dirpath:
                        continue
                    for f in files:
                        if f.endswith('.py'):
                            p = os.path.join(dirpath, f)
                            try:
                                result[p] = os.stat(p).st_mtime
                            except OSError:
                                pass
            return result

        def _watch():
            mtimes = _mtimes()
            while True:
                time.sleep(0.5)
                new = _mtimes()
                if new != mtimes:
                    mtimes = new
                    self._reload_pending = True
                    self._interrupt_prompt()

        threading.Thread(target=_watch, daemon=True).start()

    def _interrupt_prompt(self):
        try:
            app = self._session.app
            if app and app.is_running and app.loop:
                app.loop.call_soon_threadsafe(lambda: app.exit(result='__reload__'))
        except Exception:
            pass
       
    def cmdloop(self, intro=None):
        self._session = PromptSession(
            history=FileHistory(_HISTORY),
            lexer=CommandLexer(),
            completer=CmdCompleter(self),
            enable_history_search=True,
            complete_while_typing=False,
            complete_style=CompleteStyle.MULTI_COLUMN,
            style=_STYLE,
        )
        self.preloop()
        print(self.intro)
        while True:
            if self._reload_pending:
                self._reload_pending = False
                self.do_reload(None)
            try:
                line = self._session.prompt(_PROMPT)
                if line == '__reload__':
                    continue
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

    def complete_graph(self, text, line, begidx, _):
        args = line[:begidx].split()
        if len(args) == 1:
            return [k for k in GRAPHS if k.startswith(text)]
        if len(args) == 2:
            return [k for k in _namespace if k.startswith(text) and not k.startswith('_')]
        return []

    def complete_run(self, text, line, begidx, _):
        if len(line[:begidx].split()) == 1:
            return [k for k in {**ALGORITHMS, **EXPERIMENTS} if k.startswith(text)]
        return []

    # commands

    def do_run(self, line):
        """run <name> key=value [key=value ...] [-v]  — run an algorithm or experiment"""
        import inspect
        parts = line.split()
        if len(parts) < 1:
            all_names = {**ALGORITHMS, **EXPERIMENTS}
            print(f'Usage: run <name> key=value ...\nAvailable: {", ".join(all_names)}')
            return
        name, *rest = parts
        verbosity = 2 if '-v' in rest or '--verbose' in rest else 1
        rest = [r for r in rest if r not in ('-v', '--verbose')]
        entry = EXPERIMENTS.get(name) or ALGORITHMS.get(name)
        if entry is None:
            all_names = {**ALGORITHMS, **EXPERIMENTS}
            cprint([(Colors.RED, f'Unknown "{name}". Try: {", ".join(all_names)}')])
            return
        accepted = inspect.signature(entry['fn'].__init__).parameters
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
                        except Exception:
                            val = raw
            except ValueError:
                try:
                    val = eval(raw, _namespace)
                except Exception:
                    val = raw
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
            result = entry['fn'](**kwargs).run(verbosity=verbosity)
        except Exception:
            import traceback; traceback.print_exc(); return
        key = f'{name}_history'
        _namespace[key] = result
        _namespace['_last_algo'] = name
        cprint([(Colors.GREEN, f'Saved: {key}')])

    def do_graph(self, line):
        """graph <name> [variable]  — plot a graph; uses last run result if variable omitted"""
        parts = line.split()
        if not parts:
            print(f'Usage: graph <name> [variable]\nGraphs: {", ".join(GRAPHS)}')
            return
        name = parts[0]
        entry = GRAPHS.get(name)
        if entry is None:
            cprint([(Colors.RED, f'Unknown graph "{name}". Try: {", ".join(GRAPHS)}')])
            return
        if len(parts) >= 2:
            var = parts[1]
        else:
            last = _namespace.get('_last_algo')
            if last is None:
                cprint([(Colors.RED, 'No variable given and nothing has been run yet.')])
                return
            var = f'{last}_history'
        if var not in _namespace:
            cprint([(Colors.RED, f'Unknown variable "{var}".')])
            return
        try:
            entry['fn'](_namespace[var], source_name=var).plot()
        except Exception:
            import traceback; traceback.print_exc()

    def do_ls(self, _):
        """List all available commands."""
        names = [n[3:] for n in dir(self) if n.startswith('do_') and n != 'do_EOF']
        for name in sorted(names):
            doc = (getattr(self, f'do_{name}').__doc__ or '').strip().splitlines()[0]
            cprint([(Colors.GREEN, f'  {name:<20}'), ('', f' {doc}')])

    def do_reload(self, _):
        """Reload all modules from disk."""
        context.reload_context()
        cprint([(Colors.FOREST_GREEN, '↺')])


    def do_EOF(self, _):
        print('\nByeeee!')
        return True


if __name__ == '__main__':
    QuantumZoeShell().cmdloop()
