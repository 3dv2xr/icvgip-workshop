function setMenuOpen(isOpen) {
    const navigation = document.getElementById("navLinks");
    const button = document.querySelector(".menu-button");
    navigation.classList.toggle("open", isOpen);
    button.setAttribute("aria-expanded", String(isOpen));
    button.setAttribute("aria-label", isOpen ? "Close navigation" : "Open navigation");
}

function toggleMenu() {
    setMenuOpen(!document.getElementById("navLinks").classList.contains("open"));
}

document.querySelectorAll("#navLinks a").forEach((link) => {
    link.addEventListener("click", () => setMenuOpen(false));
});

document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && document.getElementById("navLinks").classList.contains("open")) {
        setMenuOpen(false);
        document.querySelector(".menu-button").focus();
    }
});
