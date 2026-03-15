const data = {detail: "error"};
const products = data.items || [];
console.log("Is products an array?", Array.isArray(products));
try {
  products.forEach(p => console.log(p));
  console.log("forEach succeeded!");
} catch (e) {
  console.log("forEach failed:", e.message);
}
