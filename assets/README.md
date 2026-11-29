# Assets e personagens abertos

## Já incluído neste projeto

**KayKit — Adventurers Character Pack** (`assets/characters/kaykit-adventurers/`)

Quatro personagens low-poly, riggados e animados, licença **CC0 1.0**:

| Personagem | Arquivo | Acessórios usados por padrão |
|---|---|---|
| Barbarian | `Barbarian.glb` | machado + escudo |
| Knight | `Knight.glb` | espada + escudo |
| Mage | `Mage.glb` | varinha + grimório |
| Rogue | `Rogue.glb` | adaga |

Todos incluem as 76 animações do pacote (Idle, Cheer, Walking, Running etc.).
O projeto usa **Cheer** em loop por padrão, mas a animação pode ser trocada em
`engine/config.py`.

Fonte: https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0  
Autor: Kay Lousberg — https://www.kaylousberg.com  
Licença completa: `assets/characters/kaykit-adventurers/LICENSE.txt`

Trocar o personagem do vídeo/cena:

```bash
./run.sh render --character Knight
./run.sh render --character Mage
./run.sh render --character Barbarian
./run.sh render --character Rogue
./run.sh render --character none
```

## Quatro fontes para trabalhos futuros

1. **Quaternius** — https://quaternius.com  
   Muitos packs low-poly, personagens riggados e a *Universal Animation Library*.
   Licença normalmente **CC0**. Melhor fonte para variedade de personagens.
2. **KayKit** — https://kaylousberg.com e https://kaylousberg.itch.io  
   Personagens estilizados riggados com animações, incluindo o pacote já
   vendorizado aqui. Licença **CC0**.
3. **Kenney** — https://kenney.nl/assets  
   Assets de jogos simples e bonitos, incluindo *Mini Characters* e
   *Animated Characters*. Licença **CC0**.
4. **Poly Pizza** — https://poly.pizza  
   Buscador de modelos 3D com filtro por licença (CC0/CC-BY). Bom para achar
   modelos avulsos e conferir a licença antes de baixar.

### Ferramentas para gerar humanoides

- **MakeHuman** — https://www.makehumancommunity.org  
  Gera personagens paramétricos; código AGPL, modelos exportados normalmente CC0.
- **MB-Lab** — https://github.com/animate1978/MB-Lab  
  Addon legado do Blender para geração de humanoides.
- **Blender Studio** — https://studio.blender.org  
  Personagens e base meshes de alta qualidade; a licença varia por asset.

## Como adicionar um quinto personagem

1. Coloque um `.glb` em `assets/characters/`.
2. Crie um `CharacterProfile` em `engine/character.py` com o nome dos meshes
   base e os equipamentos que devem ficar visíveis.
3. Adicione o nome à lista `AVAILABLE_CHARACTERS` em `engine/config.py`.
4. Rode `./run.sh render --character Nome`.

Mantenha o arquivo de licença original junto ao asset e confira a licença antes
de redistribuir. **CC0** não exige atribuição; **CC-BY** exige crédito.
