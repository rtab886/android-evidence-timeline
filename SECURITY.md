# Security and privacy

Use this tool on a private, stable copy of text dumps you are authorized to examine. Run it as an ordinary user. Keep the source and report folders away from shared or automatically synchronized locations.

The reader accepts known relative file names. It rejects symbolic links at the collection root, selected subdirectories and input files. This check assumes other processes cannot replace files during analysis. Large inputs can consume substantial memory. Use a trusted working directory and a private output parent.

Each output directory is newly created. On POSIX systems the command applies a restrictive file creation mask. Package names, user numbers, timestamps, proxy details, free text and clock references may still identify people or devices. Inspect reports as plain text before importing them into other tools. Git ignore rules are a convenience and cannot protect files already tracked.

## Reporting a problem

If the repository offers **Security → Report a vulnerability**, use that private channel. Otherwise, request a private contact channel from the maintainer without posting sensitive details. Include the tool version, Python version, expected behavior and a minimal synthetic reproduction.

Never upload device dumps, real timelines, bug reports, credentials, private identifiers or screenshots of them.

## Segurança e privacidade

Use uma cópia estável e privada de registros que você tem autorização para analisar. Execute com uma conta comum. Mantenha entradas e relatórios fora de pastas compartilhadas ou sincronizadas. Evite alterações nos arquivos durante a leitura.

Os resultados podem revelar aplicativos, usuários, horários e outros dados pessoais. Abra o relatório em um editor de texto antes de importá-lo em outro programa. As regras do Git não protegem arquivos já rastreados.

Caso esteja disponível, use **Security → Report a vulnerability** para um relato privado. Caso contrário, solicite um canal privado ao mantenedor sem expor detalhes sensíveis. Informe as versões do programa e do Python, o comportamento esperado e uma reprodução fictícia. Nunca publique dados reais do aparelho.
