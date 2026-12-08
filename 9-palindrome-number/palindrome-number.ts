function isPalindrome(x: number): boolean {
    let xArray = Array.from(String(x));
    let xLength = xArray.length - 1;

    for (let i = 0; i <= xLength; i++) {
        if(xArray[i] != xArray[xLength - i]){
            return false;
        }
    }

    return true
};