int main() {
    int idade = 21;
    int autorizado = 1;
    if (idade >= 18) {
        if (autorizado && !(idade > 100)) {
            idade = idade + 1;
        } else {
            idade = 0;
        }
    }
    return 0;
}
