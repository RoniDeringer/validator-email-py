from __future__ import annotations

# Dataset pequeno para treinar um classificador local (baseline).
# Em uma aplicação real, isso viria de um dataset versionado e maior.

SAMPLES: list[tuple[str, str]] = [
    (
        "Olá, poderia me informar o status da minha solicitação? Protocolo 12345.",
        "Produtivo",
    ),
    (
        "Bom dia, estou com erro ao acessar o sistema. Aparece mensagem de falha de autenticação.",
        "Produtivo",
    ),
    (
        "Não consigo redefinir minha senha. Poderiam ajudar?",
        "Produtivo",
    ),
    (
        "Segue em anexo o comprovante. Pode confirmar o recebimento?",
        "Produtivo",
    ),
    (
        "Preciso atualizar meus dados cadastrais, como faço?",
        "Produtivo",
    ),
    (
        "O chamado 9988 ainda está em andamento?",
        "Produtivo",
    ),
    (
        "Estou com dúvida sobre a funcionalidade de exportação. Existe algum passo a passo?",
        "Produtivo",
    ),
    (
        "Por favor, verifiquem a inconsistência no relatório. Os valores não batem.",
        "Produtivo",
    ),
    (
        "O sistema está fora do ar desde ontem. Alguma previsão?",
        "Produtivo",
    ),
    (
        "Podem reabrir o ticket? O problema voltou.",
        "Produtivo",
    ),
    (
        "Feliz Natal para todos!",
        "Improdutivo",
    ),
    (
        "Parabéns pelo excelente atendimento.",
        "Improdutivo",
    ),
    (
        "Obrigado pela ajuda!",
        "Improdutivo",
    ),
    (
        "Bom dia! Passando apenas para agradecer.",
        "Improdutivo",
    ),
    (
        "Feliz ano novo!",
        "Improdutivo",
    ),
    (
        "Agradeço a atenção e o suporte prestado.",
        "Improdutivo",
    ),
    (
        "Só confirmando que deu tudo certo aqui. Obrigado!",
        "Improdutivo",
    ),
    (
        "Excelente trabalho, equipe.",
        "Improdutivo",
    ),
]
