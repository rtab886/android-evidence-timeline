# Android Evidence Timeline

[English](README.md) · [Amostra fictícia](examples/synthetic) · [Segurança e privacidade](SECURITY.md)

Organize em ordem cronológica os registros de instalação e atualização de aplicativos, acessos e rejeições do AppOps. Cada evento aponta para o arquivo e a linha de onde saiu.

O programa trabalha com textos já coletados. Usa apenas a biblioteca padrão do Python e funciona sem internet, sem ADB e sem conexão com o celular.

## Experimente em um minuto

Na pasta do projeto, com Python 3.10 ou mais recente, execute

```sh
python3 -m android_evidence_timeline examples/synthetic
```

O exemplo gera **7 eventos e 0 registros descartados** em uma pasta nova dentro de `reports/`. Veja como três linhas da amostra distinguem dois usuários do mesmo aplicativo.

| Horário registrado | Pacote | Usuário | Evento | Fonte |
|---|---|---|---|---|
| 04/02/2026 18:30:00 | org.example.notes | 10 | Instalação | [package.txt, linha 7](examples/synthetic/package.txt#L7) |
| 05/02/2026 10:00:00.250 | org.example.notes | 0 | Acesso aos contatos | [appops.txt, linha 5](examples/synthetic/appops.txt#L5) |
| 06/02/2026 16:02:03 | org.example.notes | 10 | Acesso ao microfone rejeitado | [appops.txt, linha 9](examples/synthetic/appops.txt#L9) |

Os dados são fictícios. O acesso aos contatos aparece no usuário 0. A rejeição de uso do microfone pertence ao usuário 10. Se você agrupasse tudo só pelo nome do aplicativo, perderia essa distinção.

## Analise uma coleta local

Guarde os dados reais fora do repositório. Trabalhe com uma cópia estável e privada de arquivos que você tem autorização para analisar. Escolha uma pasta de resultados fora da coleta.

```sh
python3 -m android_evidence_timeline /caminho/da/coleta --destino /caminho/dos/relatorios
```

A pasta da coleta é obrigatória. As opções `-o`, `--output` e `--destino` são equivalentes. Use `--lang en` para ver as mensagens e as notas em inglês. O padrão é `pt`. Nos dois idiomas, o CSV mantém os mesmos campos, nomes de arquivos e códigos de evento.

Para instalar o comando em um ambiente virtual, use `python3 -m pip install .` e consulte `android-evidence-timeline --help`. A instalação pode baixar ferramentas de compilação. A execução direta a partir da pasta do projeto dispensa instalação.

### Arquivos de entrada

Forneça pelo menos um arquivo de pacotes ou AppOps em UTF-8. Para cada linha da tabela, o programa escolhe o primeiro caminho existente e registra as alternativas ignoradas no relatório.

| Fonte | Caminhos relativos em ordem de preferência |
|---|---|
| Gerenciador de pacotes | `02-autorizacoes/permissoes.txt`, `permissoes-pacotes.txt`, `package.txt` |
| AppOps | `02-autorizacoes/appops.txt`, `appops-geral.txt`, `appops.txt` |

O relatório inclui as referências de tempo que encontrar em `03-diagnosticos/horario-aparelho.txt`, `horario.txt`, `horario-aparelho.txt`, `03-diagnosticos/tempo-ligado.txt`, `tempo-ligado.txt` e `tempo-desde-inicializacao.txt`. Esses textos servem para consulta e não alteram as datas dos eventos.

O programa espera blocos de texto com recuos como os da [amostra](examples/synthetic). Reconhece `firstInstallTime`, `lastUpdateTime`, `Access:` e `Reject:` com datas locais como `2026-02-05 10:00:00.250`. Aceita espaço ou `T` entre a data e o horário e até seis casas decimais nos segundos. Outros formatos, horários relativos, conversões de fuso, arquivos compactados e relatórios completos de erros ficam fora desta versão.

### Como ler os resultados

Cada execução cria uma nova pasta e preserva os relatórios anteriores.

Desde a versão 0.1.1, os relatórios exibem caracteres de controle como códigos visíveis. Por exemplo, `\x1b` representa o caractere ESC e `\x7c` representa uma barra vertical dentro de um campo. Uma barra invertida literal aparece duplicada, então `\\x1b` indica que a fonte já continha esse texto. Para conferir o valor original, consulte a linha indicada na coleta. Os hashes continuam sendo calculados sobre os bytes originais.

| Arquivo | Conteúdo |
|---|---|
| `eventos.csv` | Eventos ordenados, em UTF-8, com cabeçalho |
| `eventos.txt` | Um evento por linha com referência à origem |
| `fontes-sha256.txt` | SHA-256 dos bytes lidos e caminhos relativos à coleta |
| `LEIA-ME.md` | Contagens, linhas descartadas, avisos, referências de horário e limites de interpretação |

O CSV contém `data_hora`, `pacote`, `usuario`, `evento`, `detalhe`, `fonte` e `linha`. A contagem de linhas começa em 1. Um usuário em branco indica que a fonte não permitiu associar aquele registro a um usuário. Os códigos de evento são `instalacao_registrada`, `atualizacao_registrada`, `acesso:OP` e `rejeicao:OP`. A sigla `OP` representa a operação do AppOps.

O relatório identifica datas impossíveis (`invalid_date`), horários em formato incompatível (`unsupported_time`) e registros sem contexto suficiente (`missing_context`). Linhas sem os marcadores esperados podem passar despercebidas. Mesmo com zero descartes, confira a fonte antes de tirar conclusões.

| Código de saída | Significado |
|---|---|
| `0` | Pelo menos um evento gravado. Confira os avisos. |
| `1` | Erro de entrada ou saída. Desconsidere relatórios incompletos. |
| `2` | Argumentos inválidos na linha de comando. |
| `3` | O programa encontrou arquivos compatíveis pelo nome, mas não reconheceu eventos. Consulte o relatório de diagnóstico. |

## Limites e privacidade

- Os horários seguem o relógio registrado. Mudanças no relógio, restaurações e reinstalações podem afetar a sequência. Em caso de empate, a ordem de exibição não indica qual evento ocorreu primeiro.
- O AppOps pode guardar apenas parte do histórico. Um acesso não comprova qual conteúdo foi lido ou enviado. Uma rejeição pode refletir uma consulta de permissão. Confira o usuário e eventuais intermediários.
- O hash permite comparar o conteúdo de dois arquivos. Ele não garante a autenticidade da coleta nem a integridade do aparelho.
- As referências às fontes usam caminhos relativos, mas os detalhes e textos de horário podem conter dados pessoais. Mantenha coletas e relatórios em local privado. Use somente exemplos fictícios em testes e relatos públicos.

## Desenvolvimento

```sh
python3 -m unittest discover -s tests -v
```

Os testes usam dados fictícios e pastas temporárias. O projeto nasceu do comando `linha-tempo-android` e usa um nome próprio para permitir que os dois convivam na mesma máquina.

[Licença MIT](LICENSE) · [Histórico de alterações](CHANGELOG.md)
