const formatter = new Intl.NumberFormat("vi-VN", {
  maximumFractionDigits: 2,
});

export const validSalary = (value) =>
  value != null && value !== "" && Number(value) > 0;

export const salary = (value) => formatter.format(Number(value));