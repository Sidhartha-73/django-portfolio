const root = document.documentElement;
const theme = document.querySelector("#theme");
const menu = document.querySelector("#menu");
const links = document.querySelector("#links");

function showTheme() {
    const dark = root.dataset.theme === "dark";
    theme.setAttribute("aria-pressed", String(dark));
    theme.querySelector("use").setAttribute("href", dark ? "#sun" : "#moon");
}

showTheme();
theme.hidden = false;
theme.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    showTheme();
    try {
        localStorage.setItem("portfolio-theme", root.dataset.theme);
    } catch {
        // The toggle still works when browser storage is disabled.
    }
});

function setMenu(open) {
    menu.setAttribute("aria-expanded", String(open));
    menu.querySelector("use").setAttribute("href", open ? "#close" : "#bars");
    links.classList.toggle("open", open);
}

menu.hidden = false;
menu.addEventListener("click", () => setMenu(!links.classList.contains("open")));
document.addEventListener("click", event => {
    if (!menu.contains(event.target)) setMenu(false);
});
document.addEventListener("keydown", event => {
    if (event.key === "Escape" && links.classList.contains("open")) {
        setMenu(false);
        menu.focus();
    }
});
document.querySelector("nav").addEventListener("focusout", event => {
    if (!event.currentTarget.contains(event.relatedTarget)) setMenu(false);
});

const sections = [...links.querySelectorAll("a"), document.querySelector(".controls a")]
    .map(link => [link, document.querySelector(link.hash)]);

function markSection() {
    const active = sections.filter(([, section]) => section.getBoundingClientRect().top <= 150).pop();
    for (const [link] of sections) {
        if (active && link === active[0]) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
    }
}

markSection();
window.addEventListener("scroll", markSection, { passive: true });
// Fragment navigation can reset focus after a form post.
window.addEventListener("load", () => {
    const feedback = document.querySelector('form [role="status"], form [aria-invalid="true"]');
    if (feedback) {
        requestAnimationFrame(() => {
            feedback.focus({ preventScroll: true });
            feedback.scrollIntoView({ block: "center" });
        });
    }
});

// A static host cannot handle a POST. Prepare a draft in the visitor's mail app.
const composer = document.querySelector("form[data-compose]");
if (composer) {
    composer.addEventListener("submit", event => {
        event.preventDefault();
        const data = new FormData(composer);
        const subject = encodeURIComponent(data.get("subject"));
        const body = encodeURIComponent(
            data.get("message") + "\n\n" + data.get("name") + "\n" + data.get("email")
        );
        window.location.href = "mailto:" + composer.dataset.compose + "?subject=" + subject + "&body=" + body;
    });
    composer.hidden = false;
}
