
const API = "http://127.0.0.1:5000/api";

let products = [];
let cart = [];

async function loadProducts() {
    try {
        const response = await fetch(`${API}/products`);
        if (!response.ok) throw new Error("Could not load products");

        products = await response.json();

        const container = document.getElementById("products");

        container.innerHTML = products.map(product => `
            <div class="product">
                <img src="${product.image_url}" alt="${product.name}">
                <h3>${product.name}</h3>
                <p>${product.description}</p>
                <h3>₹${product.price}</h3>
                <p>Stock: ${product.stock}</p>
                <button
                    onclick="addToCart(${product.id})"
                    ${product.stock < 1 ? "disabled" : ""}
                >
                    Add to Cart
                </button>
            </div>
        `).join("");

    } catch (error) {
        document.getElementById("products").textContent =
            "Unable to connect to backend.";
        console.error(error);
    }
}

function addToCart(id) {
    const product = products.find(p => p.id === id);

    const item = cart.find(p => p.product_id === id);

    if (item) {
        if (item.quantity >= product.stock) {
            alert("Stock limit reached");
            return;
        }
        item.quantity++;
    } else {
        cart.push({
            product_id: id,
            quantity: 1
        });
    }

    displayCart();
}

function displayCart() {
    const container = document.getElementById("cart-items");

    container.innerHTML = "";
    let total = 0;
    let count = 0;

    cart.forEach(item => {
        const product = products.find(
            p => p.id === item.product_id
        );

        const price = product.price * item.quantity;
        total += price;
        count += item.quantity;

        container.innerHTML += `
            <div class="cart-item">
                ${product.name} x ${item.quantity}
                = ₹${price}
                <button onclick="changeQuantity(${product.id}, -1)">-</button>
                <button onclick="changeQuantity(${product.id}, 1)">+</button>
            </div>
        `;
    });

    document.getElementById("total").textContent =
        `Total: ₹${total.toFixed(2)}`;

    document.getElementById("cart-count").textContent = count;

    if (cart.length === 0) {
        container.textContent = "Your cart is empty.";
    }
}

function changeQuantity(id, amount) {
    const item = cart.find(p => p.product_id === id);
    const product = products.find(p => p.id === id);

    item.quantity += amount;

    if (item.quantity <= 0) {
        cart = cart.filter(p => p.product_id !== id);
    } else if (item.quantity > product.stock) {
        item.quantity = product.stock;
    }

    displayCart();
}

document.getElementById("checkout-form")
.addEventListener("submit", async function(event) {

    event.preventDefault();

    if (cart.length === 0) {
        alert("Please add products to your cart");
        return;
    }

    const customerName =
        document.getElementById("customer-name").value;

    const email =
        document.getElementById("email").value;

    try {
        const response = await fetch(`${API}/orders`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                customer_name: customerName,
                email: email,
                items: cart
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Order failed");
        }

        document.getElementById("message").textContent =
            `Order successful! Order ID: ${result.order_id}`;

        cart = [];
        displayCart();
        loadProducts();
        this.reset();

    } catch (error) {
        document.getElementById("message").textContent =
            error.message;
    }
});

loadProducts();
