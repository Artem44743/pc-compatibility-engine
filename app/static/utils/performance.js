(function (root) {
  function comparePerformance(left, right) {
    if (!left || !right || left.category !== right.category || !["cpu", "gpu"].includes(left.category)) return null;
    const a = left.specifications || {}, b = right.specifications || {};
    const valid = value => typeof value === "number" && Number.isFinite(value) && value > 0;
    let first, second, method;
    if (valid(a.benchmark_score) && valid(b.benchmark_score) && typeof a.benchmark_name === "string" && a.benchmark_name.trim() && a.benchmark_name === b.benchmark_name) {
      first = a.benchmark_score; second = b.benchmark_score;
      method = `Результаты одного теста: ${a.benchmark_name}.`;
    } else if (valid(left.performance_reference?.score) && valid(right.performance_reference?.score)) {
      first = left.performance_reference.score; second = right.performance_reference.score;
      method = "Суммарный рейтинг синтетических тестов Technical City. Для видеокарт указан рейтинг базового графического процессора: версии разных производителей могут отличаться.";
    } else if (left.category === "cpu" && valid(left.cores) && valid(right.cores) && valid(left.boost) && valid(right.boost)) {
      first = left.cores * left.boost; second = right.cores * right.boost;
      method = "Условный показатель: число ядер × максимальная частота. Это не результат теста и не учитывает архитектуру и тип ядер.";
    } else return {unavailable: true};
    const difference = Math.round((Math.max(first, second) / Math.min(first, second) - 1) * 1000) / 10;
    return {first, second, difference, winner: first === second ? 0 : first > second ? 1 : 2, method};
  }
  root.comparePerformance = comparePerformance;
  if (typeof module !== "undefined" && module.exports) module.exports = comparePerformance;
})(typeof window !== "undefined" ? window : globalThis);
