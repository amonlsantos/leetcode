function divide(dividend: number, divisor: number): number {
    if (divisor == dividend) {
        return 1;
    }

    const absDivisor = Math.abs(divisor);
    let divisorAux = absDivisor;
    let dividendAux = Math.abs(dividend);
    const UPPER_LIMIT = 2147483648; // 2^31

    let remainder = dividendAux;
    let counter = 0;
    let counterTimes = 1;


    while (remainder >= absDivisor) {

        if (divisorAux <= remainder) {
            remainder = remainder - divisorAux;
            divisorAux += divisorAux
            counter += counterTimes;
            counterTimes += counterTimes;

        } else {
            divisorAux = absDivisor;
            counterTimes = 1
        }

    }


    if ((divisor < 0) != (dividend < 0)) {
        return -counter;
    }

    /*
     como eu faço a divisao somente positiva e depois inverto sinal só é precisao avaliar
    */
    if (counter >= UPPER_LIMIT) {
        counter = UPPER_LIMIT - 1;
    }


    return counter;
};