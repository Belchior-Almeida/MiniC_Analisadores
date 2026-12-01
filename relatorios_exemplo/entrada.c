/* Exemplo integrado para a apresentação. Não usa bibliotecas externas. */
int main() {
    int quantidade = 3;
    float preco = 12.5f;
    double total;

    total = quantidade * preco + 5.0;
    if (total >= 40.0 && quantidade != 0) {
        total = total - 2.0;
    } else {
        total = total + 2.0;
    }

    while (quantidade > 0) {
        quantidade = quantidade - 1;
    }
    return 0;
}

