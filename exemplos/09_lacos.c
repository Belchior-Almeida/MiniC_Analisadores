/* Laços: for com declaração, for com atribuição, for vazio e do/while. */
int main() {
    int soma = 0;
    int i;
    double media;

    for (int j = 0; j < 5; j = j + 1) {
        soma = soma + j * 2;
    }

    for (i = 10; i > 0 && soma != 0; i = i - 3) {
        if (i % 2 == 0) {
            soma = soma - 1;
        } else {
            soma = soma + 1;
        }
    }

    do {
        soma = soma / 2;
    } while (soma > 1);

    for (;;) {
        media = soma * 1.5;
        return 0;
    }
}
