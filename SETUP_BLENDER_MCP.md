# SETUP — Blender MCP (`mcp-for-blender`)

> Conector entre o **Claude Code** e um **Blender aberto**. Ele não faz parte
> do repositório: é configuração local (servidor registrado no Claude Code +
> addon dentro do Blender). Clone do repo **não** traz o conector pronto.

O conector serve apenas para o Claude dirigir o Blender via `bpy`. Sem ele, o
Blender continua funcionando normalmente para abrir e renderizar as cenas.

---

## O que é / o que não é

- **É** um servidor MCP local (`uvx mcp-for-blender`) que conversa com um
  addon rodando dentro do Blender, na porta `localhost:9876`.
- **Não** é um arquivo do projeto, nem fica dentro do `.blend`.
- **Não** funciona com Blender headless/remoto: precisa de um Blender aberto
  em modo gráfico. O nó de render remoto (descrito em `REMOTE_RENDER.md`) não
  tem o addon e não é usado para MCP.
- **Não** é compartilhado por Git: cada pessoa registra o servidor na própria
  máquina e instala o addon no próprio Blender.

## Requisitos

| Item | Observação |
|---|---|
| Blender | 4.5.x — validado com **4.5.9 LTS** |
| `uv` / `uvx` | Necessário para rodar o servidor e instalar o addon |
| Claude Code | Versão com suporte a MCP |
| Porta | `localhost:9876` livre (TCP, só local) |

---

## 1. Instalar o addon no Blender

**Blender padrão do sistema:**

```bash
uvx mcp-for-blender install-addon
```

**Blender portátil (como o deste projeto):**

```bash
# a partir da raiz do repo
uvx mcp-for-blender install-addon --addons-dir .blender/home/scripts/addons
```

> `.blender/` é ignorado pelo Git — o Blender portátil e o addon não viajam
> no clone.

**Alternativa manual:** no Blender, `Edit → Preferences → Add-ons →
Install from Disk…` e selecionar o arquivo `blender_mcp.py`.

## 2. Habilitar e iniciar o servidor no Blender

1. Abra o Blender **em modo gráfico**.
2. `Edit → Preferences → Add-ons` → habilite **“Interface: Blender MCP”**.
3. Na viewport 3D, pressione **`N`** → aba **MCP for Blender** →
   **Start MCP Server**.
4. Confirme que está escutando em `localhost:9876`.

O addon normalmente está configurado para iniciar junto com o Blender; se não
estiver, basta clicar em **Start MCP Server** após abrir.

## 3. Registrar o servidor no Claude Code

**Escopo user** (vale para todos os projetos da máquina):

```bash
claude mcp add --scope user blender -- uvx mcp-for-blender
```

**Escopo projeto** (versionável em `.mcp.json`, se o time quiser):

```json
{
  "mcpServers": {
    "blender": {
      "command": "uvx",
      "args": ["mcp-for-blender"]
    }
  }
}
```

Use `uvx` sem caminho absoluto — caminhos como `/home/fulano/.local/bin/uvx`
só existem na máquina de quem configurou.

Depois de registrar, **reinicie o Claude Code** para as ferramentas
`mcp__blender__*` aparecerem. Na primeira abertura, o Claude Code pede
aprovação do servidor/ferramentas.

## 4. Verificar

```bash
claude mcp list
# blender: ... - ✔ Connected
```

No Claude Code, peça para chamar `get_addon_status`. O retorno esperado (nesta
configuração) traz algo como:

- `blender_version`: `4.5.9 LTS`
- `protocol_version`: `17` (deve bater com `expected_protocol_version`)
- `addon_version`: `[2, 0]`
- `up_to_date`: `true`

Se as ferramentas não aparecerem, o problema costuma ser: servidor não
registrado, Claude Code não reiniciado, ou Blender fechado/servidor parado.

## 5. Versões e atualização

O addon e o servidor precisam falar o mesmo protocolo. Se `get_addon_status`
indicar `up_to_date: false`:

```bash
uvx mcp-for-blender install-addon
```

Depois, no Blender: desabilite/reabilite o addon em Preferences (ou reinicie o
Blender) e clique em **Start MCP Server** de novo.

## 6. Bibliotecas e geradores (opcional)

Na sidebar (`N` → MCP for Blender) ficam os toggles de bibliotecas:

- **Poly Haven** — funciona sem chave.
- **Poly Pizza** e **Sketchfab** — exigem **API key** no painel.
- Geradores (Tripo, Hunyuan3D, Hyper3D, Meshy, World Labs) e mídia
  (imagem/vídeo) pedem chave ou plano.

Os toggles também existem por cena, nas propriedades do Blender:
`scene.blendermcp_use_polyhaven`, `..._sketchfab`, `..._polypizza`.

## 7. Solução de problemas

| Sintoma | Causa provável / correção |
|---|---|
| Nenhuma ferramenta `mcp__blender__*` | Servidor não registrado ou Claude Code não reiniciado. Rode `claude mcp list` |
| `Connection refused` / addon não conecta | Blender fechado, addon desabilitado ou servidor não iniciado (`N` → Start MCP Server) |
| “switched off” ao buscar assets | Toggle da biblioteca desligado; ligue em `N` → MCP for Blender |
| “API key is not configured” | Poly Pizza/Sketchfab sem chave no painel |
| Protocolo/versão incompatível | `uvx mcp-for-blender install-addon` + reabilitar o addon |
| Porta 9876 ocupada | Feche outra instância do Blender/servidor ou ajuste a porta |
| Funciona em um projeto e não em outro | Registro em escopo user/projeto ou `.mcp.json` ausente |

## 8. Segurança

- O addon executa **código Python arbitrário** no Blender (`bpy`). Use só em
  máquina confiável e com o servidor em `localhost`.
- Mantenha `allow_remote_connections` desligado (padrão); não exponha a porta
  9876 na rede.
- A telemetria do addon pode ser controlada pelo próprio painel
  (`set_telemetry_consent`); nesta configuração está desligada.
- Nada de chaves, `.ssh`, `credenciais.txt` ou tokens no Git — o
  `.gitignore` já cobre esses arquivos.
- As permissões de ferramentas do Claude Code ficam em
  `.claude/settings.local.json` (ignorado pelo Git), então não são
  compartilhadas.

## 9. Neste repositório

| Item | Caminho |
|---|---|
| Blender portátil | `.blender/` (ignorado pelo Git) |
| Addon instalado | `.blender/home/scripts/addons/blender_mcp.py` |
| Preferências do Blender portátil | `.blender/home/config/blender/userpref.blend` |
| Cena do projeto do avião | `projects/house_bomb/house_bomb.blend` (versionável) |
| Registro MCP | Config local do Claude Code — **não** está no repo |

- Este projeto usa o Blender portátil via `./run.sh gui`. Para instalar o
  addon nele: `uvx mcp-for-blender install-addon --addons-dir .blender/home/scripts/addons`.
- O `house_bomb.blend` abre sem MCP; o conector só é necessário para o Claude
  editar a cena em tempo real.
- Arquivos `.mp4` continuam ignorados pelo Git; os `.blend` de `projects/` são
  liberados pela exceção `!projects/**/*.blend` no `.gitignore` raiz.

## 10. Checklist rápido

1. `uv --version` e `claude --version` funcionam.
2. `uvx mcp-for-blender install-addon` (ou com `--addons-dir` no portátil).
3. Abrir Blender gráfico → habilitar addon → `N` → **Start MCP Server**.
4. `claude mcp add --scope user blender -- uvx mcp-for-blender`.
5. Reiniciar o Claude Code.
6. `claude mcp list` → **Connected**.
7. Chamar `get_addon_status` e conferir protocolo/versão.
