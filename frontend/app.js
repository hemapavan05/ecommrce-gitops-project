const API_BASE = "/api";
let allProducts = [];
let selectedCategory = "All";
let cart = JSON.parse(localStorage.getItem("novacart") || "[]");

async function fetchProducts() {
  const grid = document.getElementById("product-grid");
  try {
    const res = await fetch(`${API_BASE}/products`);
    allProducts = await res.json();
    filterProducts();
  } catch (err) {
    grid.innerHTML = "<p>Unable to connect to catalog service.</p>";
  }
}

function setCategory(category, btn) {
  selectedCategory = category;
  document.querySelectorAll(".cat-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  filterProducts();
}

function filterProducts() {
  const term = document.getElementById("search-input").value.toLowerCase();
  const filtered = allProducts.filter(p => {
    const matchesCat = selectedCategory === "All" || p.category === selectedCategory;
    const matchesText = p.name.toLowerCase().includes(term) || p.description.toLowerCase().includes(term);
    return matchesCat && matchesText;
  });

  const grid = document.getElementById("product-grid");
  grid.innerHTML = filtered.map(p => `
    <div class="product-card">
      <img src="${p.image_url}" alt="${p.name}" />
      <div class="card-body">
        <span class="card-cat">${p.category}</span>
        <h3 class="card-title">${p.name}</h3>
        <p class="card-desc">${p.description}</p>
        <div class="card-footer">
          <div>
            <div class="price">$${Number(p.price).toFixed(2)}</div>
            <div class="stock">${p.stock} in stock</div>
          </div>
          <button class="btn-primary" onclick="addToCart(${p.id})">Add to Cart</button>
        </div>
      </div>
    </div>
  `).join("");
}

function addToCart(productId) {
  const product = allProducts.find(p => p.id === productId);
  if (!product) return;
  const existing = cart.find(item => item.id === productId);
  if (existing) {
    existing.qty += 1;
  } else {
    cart.push({ id: product.id, name: product.name, price: Number(product.price), qty: 1 });
  }
  saveAndRenderCart();
}

function updateQty(productId, delta) {
  const item = cart.find(i => i.id === productId);
  if (!item) return;
  item.qty += delta;
  if (item.qty <= 0) {
    cart = cart.filter(i => i.id !== productId);
  }
  saveAndRenderCart();
}

function saveAndRenderCart() {
  localStorage.setItem("novacart", JSON.stringify(cart));
  const totalCount = cart.reduce((acc, i) => acc + i.qty, 0);
  document.getElementById("cart-count").textContent = totalCount;

  const itemsContainer = document.getElementById("cart-items");
  if (cart.length === 0) {
    itemsContainer.innerHTML = "<p>Your cart is empty.</p>";
  } else {
    itemsContainer.innerHTML = cart.map(item => `
      <div class="cart-item">
        <div>
          <strong>${item.name}</strong><br/>
          <small>$${item.price.toFixed(2)} each</small>
        </div>
        <div class="qty-controls">
          <button onclick="updateQty(${item.id}, -1)">-</button>
          <span>${item.qty}</span>
          <button onclick="updateQty(${item.id}, 1)">+</button>
        </div>
      </div>
    `).join("");
  }

  const subtotal = cart.reduce((acc, i) => acc + i.price * i.qty, 0);
  const shipping = subtotal > 100 || subtotal === 0 ? 0 : 12.0;
  document.getElementById("cart-subtotal").textContent = subtotal.toFixed(2);
  document.getElementById("cart-shipping").textContent = shipping === 0 ? "FREE" : `$${shipping.toFixed(2)}`;
  document.getElementById("cart-total").textContent = (subtotal + shipping).toFixed(2);
}

function toggleCart() {
  document.getElementById("cart-drawer").classList.toggle("hidden");
}

async function submitOrder(e) {
  e.preventDefault();
  if (cart.length === 0) return;
  const msg = document.getElementById("checkout-msg");
  const payload = {
    customer_name: document.getElementById("cust-name").value,
    customer_email: document.getElementById("cust-email").value,
    shipping_address: document.getElementById("cust-address").value,
    items: cart
  };

  try {
    const res = await fetch(`${API_BASE}/orders`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed");
    msg.style.color = "#16a34a";
    msg.textContent = `Order #${data.order_id} confirmed! Total: $${data.total.toFixed(2)}`;
    cart = [];
    saveAndRenderCart();
    e.target.reset();
    fetchProducts();
  } catch (err) {
    msg.style.color = "#dc2626";
    msg.textContent = err.message;
  }
}

async function toggleOrdersModal() {
  const modal = document.getElementById("orders-modal");
  modal.classList.toggle("hidden");
  if (!modal.classList.contains("hidden")) {
    const list = document.getElementById("orders-list");
    try {
      const res = await fetch(`${API_BASE}/orders`);
      const orders = await res.json();
      list.innerHTML = orders.length ? orders.map(o => `
        <div class="order-card">
          <strong>Order #${o.id}</strong> — $${Number(o.total).toFixed(2)} (${o.status})<br/>
          <small>Customer: ${o.customer_name} | ${o.created_at}</small>
        </div>
      `).join("") : "<p>No orders placed yet.</p>";
    } catch {
      list.innerHTML = "<p>Could not load orders.</p>";
    }
  }
}

saveAndRenderCart();
fetchProducts();