function romanToInt(s: string): number {
    const romanInt: Record<string, number> = {
        'I': 1,
        'V': 5,
        'X': 10,
        'L': 50,
        'C': 100,
        'D': 500,
        'M': 1000
    }

    let int = 0;
    for (let i = 0; i < s.length; i++) {
        let letter = s.charAt(i);
        let nextLetter = s.charAt(i + 1);

        if (romanInt[letter] < romanInt[nextLetter]) {
            int -= romanInt[letter];
        } else {
            int += romanInt[letter];
        }

    }

    return int;
};