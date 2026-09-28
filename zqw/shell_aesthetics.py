intro = (
    '\033[1;36m============================================================================================================\033[0m\n'
    '        .-o-.            .-o-.              .-o-.            .-o-.               \n'
    '     o-(   )-o       o-(   )-o          o-(   )-o       o-(   )-o               \n'
    "        `-o-'            `-o-'              `-o-'              `-o-'               \n"
    '\033[1;36m             ≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈\033[0m'
    '        \033[1;38;5;201mq0: ──H──●──────M\033[0m\n'
    '\033[1;36m          ≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈\033[0m'
    '        \033[1;38;5;201mq1: ──H──⊕──X───M\033[0m\n'
    '\033[1;36m           ≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈≈\033[0m'
    '        \033[1;38;5;201mq2: ──X────────M\033[0m\n'
    '              \033[1;36m)))\033[0m   ~~        ~~   \033[1;36m(((\033[0m        .---------------------------.\n'
    '              \033[1;36m(((\033[0m  \033[1;38;5;93m[O]\033[0m        \033[1;38;5;93m[O]\033[0m  \033[1;36m)))\033[0m       |   Learning is fun! :)   |\n'
    '              \033[1;36m)))\033[0m      <            \033[1;36m(((\033[0m       \'---------------------------\'\n'      "              \033[1;36m(((\033[0m  '\\\\__________/`   \033[1;36m)))\033[0m                 \\\n"
    '              \033[1;36m)))\\\\______________/((\033[0m                  \\\n'
    '                      _) (_                               \\\n''                     / \\_/ \\            ____        _____\n'
    '                    /(     )\\          /\\\\\' .\\\\      / .  /\\\\\n'
    '                   // )___( \\\\        /: \\\\___\\\\    /____/..\\\\\n'
    '                   \\\\(     )//         \\\' / . /    \\\'  \\\'\\\\  /\n'
    '                    (       )           \\\\/___/      \\\'__\\\'\\\\/\n'
    '                     |  |  |                               \n'
    '                      | | |                                \n'
    '\n'
    '\033[1;36m============================================================================================================\033[0m\n'
    "                        Zoe's Quantum Workspace                                 \n"
    '\033[1;36m============================================================================================================\033[0m\n'
    'type \033[1mhelp\033[0m or \033[1mlist_algorithms\033[0m to start'
)

from prompt_toolkit import print_formatted_text
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.styles import Style


class Colors:
    TEAL         = 'class:teal'
    VIOLET       = 'class:violet'
    FUCHSIA      = 'class:fuchsia'
    FOREST_GREEN = 'class:forest-green'
    GREEN        = 'class:green'
    RED          = 'class:red'
    PINK         = 'class:pink'  
    RST          = ''


style = Style.from_dict({
    'teal':         'fg:ansicyan bold',
    'violet':       'fg:#9057d4 bold',
    'fuchsia':      'fg:#d966cc bold',
    'forest-green': 'fg:#008700 bold',
    'green':        'fg:ansigreen',
    'red':          'fg:ansired',
    'pink':         'fg:#ff87af bold',
    'cmd':            'fg:#008700 bold',
    'cmd-algo':       'fg:ansicyan bold',
    'cmd-algo-classical': 'fg:#5f8787 bold',
    'cmd-exp':        'fg:#9057d4 bold',
    'cmd-graph-name': 'fg:#d966cc bold',
    'completion-menu':                         'bg:default',
    'completion-menu.completion':              'bg:default fg:white',
    'completion-menu.completion.current':      'noinherit bg:#ffffff fg:#1c1c2e bold',
    'completion-menu.meta.completion':         'bg:default fg:#888888',
    'completion-menu.meta.completion.current': 'noinherit bg:#ffffff fg:#1c1c2e',
    'scrollbar.background': 'bg:default',
    'scrollbar.button':     'bg:#ffffff',
})


def cprint(parts, end='\n', flush=False):
    print_formatted_text(FormattedText(parts), style=style, end=end, flush=flush)


prompt = FormattedText([
    (Colors.TEAL,    '>'),
    (Colors.VIOLET,  '>'),
    (Colors.FUCHSIA, '>'),
    ('', ' '),
])
