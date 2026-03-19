from __future__ import annotations


def build_template_reply(category: str, subject: str = "") -> str:
    subject = (subject or "").strip()
    subject_part = f" sobre \"{subject}\"" if subject else ""

    if category == "Produtivo":
        return (
            "Olá! Obrigado pelo contato.\n\n"
            f"Recebemos sua solicitação{subject_part} e vamos verificar. "
            "Se possível, envie o número de protocolo/chamado (se houver) e mais detalhes (erro, horário, ambiente).\n\n"
            "Atenciosamente,\nEquipe de Atendimento"
        )

    return (
        "Olá! Muito obrigado pela mensagem.\n\n"
        "Ficamos à disposição caso precise de suporte ou tenha alguma solicitação.\n\n"
        "Atenciosamente,\nEquipe de Atendimento"
    )
