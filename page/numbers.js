// home/numbers.py in JavaScript: the two loops of the finite elements that have to be fast.
M.numbers = {
  zeros: n => new Float64Array(n),
  dot(a, i, b, j, n) {
    let s = 0, k = 0;
    for (; k + 3 < n; k += 4) s += a[i + k] * b[j + k] + a[i + k + 1] * b[j + k + 1] + a[i + k + 2] * b[j + k + 2] + a[i + k + 3] * b[j + k + 3];
    for (; k < n; k++) s += a[i + k] * b[j + k];
    return s;
  },
  add_scaled(a, i, b, factor) { for (let k = 0; k < b.length; k++) a[i + k] += factor * b[k]; },
};
