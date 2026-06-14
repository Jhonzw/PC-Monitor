# PC Monitor

Widget flutuante leve pra Windows que mostra em tempo real:

- **CPU**: uso (%), temperatura (°C) e potência (W)
- **GPU**: uso (%), temperatura (°C), potência (W) e memória usada
- **RAM**: uso (%) e GB usados/total
- **Total estimado (W)**: soma da potência medida da CPU + GPU + uma base estimada

Janela pequena, sem borda, **sempre no topo** e **arrastável**. Consome ~85 MB de RAM
e CPU desprezível.

## Como iniciar

Dê dois cliques no atalho **PC Monitor** (Área de Trabalho) ou no arquivo
`PC Monitor.vbs`. Vai aparecer um pedido do Windows (**UAC**) — é necessário porque a
leitura de temperatura/potência da CPU usa um driver de kernel.

- Arraste pela área do widget pra reposicionar (a posição é lembrada).
- Botão direito: ligar/desligar "sempre no topo", reposicionar, fechar.
- `Esc` ou o `✕` fecham.

## Como funciona (por baixo)

| Dado | Fonte |
|------|-------|
| Uso da CPU / RAM | `psutil` |
| Temp. e potência da CPU | LibreHardwareMonitorLib (via `pythonnet`) lendo MSR/RAPL |
| Acesso ao MSR no kernel | driver **PawnIO** (assinado; não está na blocklist da Microsoft) |
| GPU (uso/mem/temp/W) | NVML (`nvidia-ml-py`), com fallback pro `nvidia-smi` |

### Sobre o "Total estimado"
**Não dá pra medir o consumo real na tomada por software** — só com um medidor físico.
O número aqui é: `potência da CPU + potência da GPU + base do sistema`. A base
(placa-mãe, RAM, SSD/HD, ventoinhas, USB) é uma **estimativa** fixa de **22 W**.
Pra ajustar, edite `BASE_SYSTEM_W` no topo de `sensors.py`.

## Instalação (a partir do clone)
Pré-requisitos: **Windows** + **Python 3** no PATH + GPU **NVIDIA** (pra dados da GPU).

```powershell
git clone https://github.com/Jhonzw/PC-Monitor.git
cd PC-Monitor
.\setup.ps1
```

O `setup.ps1` faz tudo: instala os pacotes Python, baixa as DLLs do
LibreHardwareMonitor pra `lib/` e instala o driver PawnIO via winget.
Depois é só rodar `PC Monitor.vbs`.

### Dependências
- Python: `psutil`, `pythonnet`, `nvidia-ml-py`
- Driver: **PawnIO** (`winget install namazso.PawnIO`)
- DLLs do LibreHardwareMonitor 0.9.6 em `lib/` (baixadas pelo setup, não versionadas)

## Arquivos
- `widget.py` — interface (Tkinter)
- `sensors.py` — leitura dos sensores
- `PC Monitor.vbs` — inicia como admin, sem console
- `debug.bat` — roda com console pra ver erros
- `lib/` — DLLs do LibreHardwareMonitor
- `config.json` — posição salva da janela (criado em uso)
- `pc_monitor.log` — log de erros (criado se houver)

## Problemas?
Rode `debug.bat` pra ver mensagens. Se a CPU mostrar `—`:
1. Confirme que abriu como admin (UAC).
2. Confirme o PawnIO: `winget list namazso.PawnIO` e o serviço `PawnIO` rodando.

## Desinstalar
Apague a pasta `PCMonitor` e o atalho. Opcional: `winget uninstall namazso.PawnIO`
e `pip uninstall psutil pythonnet nvidia-ml-py`.
