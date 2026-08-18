"""
tools.py — Definições de ferramentas OpenAI para o Jarvis v4.5
──────────────────────────────────────────────────────────────
Schema function-calling expandido com novas actions avançadas.
"""

TOOLS = [
    {
    "type": "function",
    "function": {
        "name": "create_note",
        "description": "Cria uma nota no Obsidian para guardar informações importantes",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Título da nota"
                },
                "content": {
                    "type": "string",
                    "description": "Conteúdo da nota"
                }
            },
            "required": ["title", "content"]
        }
    }
},
{
    "type": "function",
    "function": {
        "name": "read_note",
        "description": "Lê uma nota salva no Obsidian",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Nome da nota"
                }
            },
            "required": ["title"]
        }
    }
},
    {
        "type": "function",
        "function": {
            "name": "answer",
            "description": "Responde ao usuário sem executar ações no computador. Use para conversas, explicações e raciocínio puro.",
            "parameters": {
                "type": "object",
                "properties": {
                    "response": {
                        "type": "string",
                        "description": "Resposta completa em português",
                    }
                },
                "required": ["response"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": "Abre um aplicativo instalado no Windows.",
            "parameters": {
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "Nome do app: spotify, discord, chrome, vscode, notepad, calc, explorer, cmd, powershell, etc.",
                    }
                },
                "required": ["app_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_url",
            "description": "Abre um site no navegador padrão ou em um navegador específico.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "URL completa ou domínio (ex: google.com)",
                    },
                    "browser": {
                        "type": "string",
                        "description": "Navegador preferido: opera, chrome, firefox, edge, default",
                    },
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_folder",
            "description": "Abre uma pasta do sistema de arquivos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "folder": {
                        "type": "string",
                        "description": "Nome da pasta: desktop, downloads, documents, music, pictures, videos, projects",
                    }
                },
                "required": ["folder"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Pesquisa informações na web via DuckDuckGo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Termos de busca em português ou inglês",
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_code",
            "description": "Gera um arquivo de código completo, funcional e comentado.",
            "parameters": {
                "type": "object",
                "properties": {
                    "description": {
                        "type": "string",
                        "description": "Descrição detalhada do que o programa deve fazer",
                    },
                    "lang": {
                        "type": "string",
                        "description": "Linguagem: python, cpp, js",
                    },
                    "editor": {
                        "type": "string",
                        "description": "Abrir no editor após criar: vscode ou vazio",
                    },
                    "run_after": {
                        "type": "boolean",
                        "description": "Executar automaticamente após criar (somente Python)",
                    },
                },
                "required": ["description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_code",
            "description": "Executa um arquivo de código existente no disco.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Caminho completo do arquivo",
                    }
                },
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "screenshot",
            "description": "Captura a tela, analisa o conteúdo visual ou extrai texto (OCR).",
            "parameters": {
                "type": "object",
                "properties": {
                    "mode": {
                        "type": "string",
                        "description": "capture: salvar imagem | analyze: descrever tela | ocr: extrair texto",
                    },
                    "question": {
                        "type": "string",
                        "description": "Pergunta sobre o conteúdo da tela (usar com mode=analyze)",
                    },
                },
                "required": ["mode"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "system_info",
            "description": "Obtém informações de hardware e sistema operacional.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "Escopo: all, cpu, mem, disk, os",
                    }
                },
                "required": ["target"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": "Digita texto automaticamente no campo de texto ativo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "Texto a ser digitado",
                    }
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "click",
            "description": "Move o mouse e clica em coordenadas específicas da tela.",
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {"type": "integer", "description": "Coordenada X"},
                    "y": {"type": "integer", "description": "Coordenada Y"},
                },
                "required": ["x", "y"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Lê e resume o conteúdo de um arquivo de texto, PDF ou DOCX.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Caminho absoluto ou relativo do arquivo",
                    }
                },
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_shell_command",
            "description": "Executa um comando no shell do Windows (cmd/PowerShell). Use com cautela.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Comando a ser executado (ex: dir, echo hello, python script.py)",
                    }
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": "Cria ou sobrescreve um arquivo de texto com o conteúdo fornecido.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Caminho completo do novo arquivo",
                    },
                    "content": {
                        "type": "string",
                        "description": "Conteúdo textual do arquivo",
                    },
                },
                "required": ["filepath", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Edita um arquivo existente substituindo um trecho de texto por outro.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Caminho do arquivo a editar",
                    },
                    "old_text": {
                        "type": "string",
                        "description": "Texto existente que será localizado e substituído",
                    },
                    "new_text": {
                        "type": "string",
                        "description": "Novo texto que substituirá o old_text",
                    },
                },
                "required": ["filepath", "old_text", "new_text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "explain_code",
            "description": "Envia código para análise detalhada pelo assistente.",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "Código fonte completo a ser analisado",
                    }
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_project",
            "description": "Cria uma estrutura de projeto com múltiplos arquivos de uma só vez.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Nome da pasta raiz do projeto",
                    },
                    "files": {
                        "type": "object",
                        "description": "Dicionário onde a chave é o nome do arquivo (com subpasta se necessário) e o valor é o conteúdo",
                    },
                },
                "required": ["name", "files"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_control",
            "description": "Controla o navegador via Playwright. Ações: go_to, search, click, type, scroll, fill_form, smart_click, smart_type, get_text, press, close. Use para navegação web automatizada.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "description": "go_to | search | click | type | scroll | fill_form | smart_click | smart_type | get_text | press | close",
                    },
                    "url": {"type": "string", "description": "URL para go_to"},
                    "query": {"type": "string", "description": "Termo de busca"},
                    "engine": {"type": "string", "description": "google | bing | duckduckgo"},
                    "selector": {"type": "string", "description": "CSS selector"},
                    "text": {"type": "string", "description": "Texto para digitar ou clicar"},
                    "description": {"type": "string", "description": "Descrição do elemento para smart_click/smart_type"},
                    "direction": {"type": "string", "description": "up | down | left | right"},
                    "amount": {"type": "integer", "description": "Quantidade de scroll"},
                    "key": {"type": "string", "description": "Tecla para pressionar"},
                    "fields": {"type": "object", "description": "Dicionário {selector: valor} para fill_form"},
                    "clear_first": {"type": "boolean", "description": "Limpar campo antes de digitar"},
                    "incognito": {"type": "boolean", "description": "Modo anônimo"},
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "computer_control",
            "description": "Controle avançado do computador via PyAutoGUI. Ações: type, smart_type, click, double_click, right_click, hotkey, press, scroll, move, drag, copy, paste, screenshot, wait, wait_image, clear_field, focus_window, screen_find, screen_click, random_data.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "description": "type | smart_type | click | double_click | right_click | hotkey | press | scroll | move | drag | copy | paste | screenshot | wait | wait_image | clear_field | focus_window | screen_find | screen_click | random_data | user_data",
                    },
                    "text": {"type": "string", "description": "Texto para digitar"},
                    "x": {"type": "integer", "description": "Coordenada X"},
                    "y": {"type": "integer", "description": "Coordenada Y"},
                    "x1": {"type": "integer", "description": "Início drag X"},
                    "y1": {"type": "integer", "description": "Início drag Y"},
                    "x2": {"type": "integer", "description": "Fim drag X"},
                    "y2": {"type": "integer", "description": "Fim drag Y"},
                    "keys": {"type": "string", "description": "Teclas para hotkey (ex: ctrl+c)"},
                    "key": {"type": "string", "description": "Tecla única"},
                    "direction": {"type": "string", "description": "up | down | left | right"},
                    "amount": {"type": "integer", "description": "Quantidade"},
                    "seconds": {"type": "number", "description": "Segundos para wait"},
                    "image": {"type": "string", "description": "Caminho da imagem para click/wait_image"},
                    "description": {"type": "string", "description": "Descrição para screen_find/screen_click"},
                    "path": {"type": "string", "description": "Caminho para screenshot"},
                    "title": {"type": "string", "description": "Título da janela para focus"},
                    "type_data": {"type": "string", "description": "Tipo de dado aleatório: name, email, password, etc."},
                    "field": {"type": "string", "description": "Campo de user_data"},
                    "clear_first": {"type": "boolean", "description": "Limpar antes de digitar"},
                    "duration": {"type": "number", "description": "Duração do movimento"},
                    "timeout": {"type": "integer", "description": "Timeout para wait_image"},
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "code_helper",
            "description": "Agente de código inteligente. Ações: write, edit, explain, run, build, optimize, screen_debug. O build executa código, detecta erros e corrige automaticamente (até 3 tentativas).",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "description": "write | edit | explain | run | build | optimize | screen_debug | auto",
                    },
                    "description": {
                        "type": "string",
                        "description": "Descrição do que fazer / problema a analisar",
                    },
                    "language": {"type": "string", "description": "Linguagem (default: python)"},
                    "output_path": {"type": "string", "description": "Caminho para salvar"},
                    "file_path": {"type": "string", "description": "Arquivo existente"},
                    "code": {"type": "string", "description": "Código raw"},
                    "args": {"type": "array", "description": "Argumentos CLI", "items": {"type": "string"}},
                    "timeout": {"type": "integer", "description": "Timeout execução (default: 30)"},
                    "instruction": {"type": "string", "description": "Instrução para edit"},
                },
                "required": ["action"],
            },
        },
    },

{
    "type": "function",
    "function": {
        "name": "ask_jarvis",
        "description": "Delega raciocinio pesado para o nucleo central (OpenClaw): planejamento de projetos, analises financeiras, planilhas, pesquisas complexas, decisoes estrategicas. Use SEMPRE que a tarefa exigir inteligencia alem da sua capacidade local.",
        "parameters": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "A pergunta ou tarefa a ser delegada ao nucleo central"
                }
            },
            "required": ["question"]
        }
    }
},
]