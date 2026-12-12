const API_URL = "/api";
let products = [];
let cart = [];

// DOM Elements
const productGrid = document.getElementById("product-grid");
const cartDrawer = document.getElementById("cart-drawer");
const cartItemsContainer = document.getElementById("cart-items");
const cartCountEl = document.getElementById("cart-count");
const cartTotalEl = document.getElementById("cart-total");
const checkoutForm = document.getElementById("checkout-form");
const orderStatusEl = document.getElementById("order-status");

// Toggle Cart Drawer
document.getElementById("cart-toggle-btn").addEventListener("click", () => {
    cartDrawer.classList.remove("hidden");
});
document.getElementById("close-cart-btn").addEventListener("click", () => {
    cartDrawer.classList.add("hidden");
});

// Fetch Products from Python/MySQL Backend
async function loadProducts() {
    try {
        const res = await fetch(`${API_URL}/products`);
        if (!res.ok) throw new Error("Failed to fetch products");
        products = await res.json();
        renderProducts();
    } catch (err) {
        productGrid.innerHTML = "<p>Failed to load products. Check MySQL connection.</p>";
    }
}

// Render Product Cards
function renderProducts() {
    productGrid.innerHTML = products.map(product => `
        <div class="card">
            <img src="${product.image_url}" alt="${product.name}">
            <div class="card-body">
                <h3>${product.name}</h3>
                <p>${product.description}</p>
                <div class="card-footer">
                    <span class="price">$${Number(product.price).toFixed(2)}</span>
                    <button 
                        class="btn-primary" 
                        onclick="addToCart(${product.id})"
                        ${product.stock === 0 ? "disabled" : ""}>
                        ${product.stock === 0 ? "Out of Stock" : `Add (${product.stock} left)`}
                    </button>
                </div>
            </div>
        </div>
    `).join("");
}

// Add Item to Cart
function addToCart(productId) {
    const product = products.find(p => p.id === productId);
    const existingItem = cart.find(item => item.id === productId);

    if (existingItem) {
        if (existingItem.quantity < product.stock) {
            existingItem.quantity += 1;
        } else {
            alert("Maximum available stock reached.");
        }
    } else {
        cart.push({ id: product.id, name: product.name, price: Number(product.price), quantity: 1 });
    }
    updateCartUI();
}

// Remove Item from Cart
function removeFromCart(productId) {
    cart = cart.filter(item => item.id !== productId);
    updateCartUI();
}

// Update Cart UI & Totals
function updateCartUI() {
    const totalItems = cart.reduce((sum, item) => sum + item.quantity, 0);
    const totalPrice = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);

    cartCountEl.textContent = totalItems;
    cartTotalEl.textContent = totalPrice.toFixed(2);

    if (cart.length === 0) {
        cartItemsContainer.innerHTML = "<p>Your cart is empty.</p>";
        return;
    }

    cartItemsContainer.innerHTML = cart.map(item => `
        <div class="cart-item">
            <div>
                <strong>${item.name}</strong><br>
                <small>$${item.price.toFixed(2)} x ${item.quantity}</small>
            </div>
            <button onclick="removeFromCart(${item.id})">Remove</button>
        </div>
    `).join("");
}

// Submit Order to Python/MySQL Backend
checkoutForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (cart.length === 0) {
        orderStatusEl.textContent = "Your cart is empty.";
        orderStatusEl.style.color = "red";
        return;
    }

    const payload = {
        customer_name: document.getElementById("customer-name").value,
        customer_email: document.getElementById("customer-email").value,
        items: cart.map(item => ({ id: item.id, quantity: item.quantity }))
    };

    try {
        const res = await fetch(`${API_URL}/orders`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await res.json();

        if (res.ok) {
            orderStatusEl.textContent = `${data.message} (Order #${data.order_id})`;
            orderStatusEl.style.color = "green";
            cart = [];
            updateCartUI();
            checkoutForm.reset();
            loadProducts(); // Refresh stock counts from MySQL
        } else {
            orderStatusEl.textContent = data.error;
            orderStatusEl.style.color = "red";
        }
    } catch (err) {
        orderStatusEl.textContent = "Network error submitting order.";
        orderStatusEl.style.color = "red";
    }
});

// Initialize
loadProducts();
updateCartUI();
