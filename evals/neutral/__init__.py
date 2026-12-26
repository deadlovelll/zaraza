from . import chat, literal, names, phrases, tech


def load_neutral():
    return [
        (text, [], [group])
        for group, module in (("chat", chat), ("literal", literal), ("names", names),
                              ("phrases", phrases), ("tech", tech))
        for text in module.cases()
    ]
