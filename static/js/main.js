const menuToggle = document.querySelector(".menu-toggle");
const navLinks = document.querySelector("#primary-navigation");

if (menuToggle && navLinks) {

    menuToggle.addEventListener("click", function () {

        const isOpen =
            menuToggle.getAttribute("aria-expanded") === "true";

        menuToggle.setAttribute(
            "aria-expanded",
            String(!isOpen)
        );

        navLinks.classList.toggle("is-open", !isOpen);

    });

    navLinks.querySelectorAll("a").forEach(function (link) {

        link.addEventListener("click", function () {

            navLinks.classList.remove("is-open");

            menuToggle.setAttribute("aria-expanded", "false");

        });

    });

}


/* YEMAN PROJECT GALLERY */

document.querySelectorAll("[data-interface-carousel]").forEach(function (carousel) {

    const track = carousel.querySelector("[data-interface-track]");
    const viewport = carousel.querySelector("[data-interface-viewport]");
    const previousButton = carousel.querySelector("[data-interface-prev]");
    const nextButton = carousel.querySelector("[data-interface-next]");
    const dotsContainer = carousel.querySelector("[data-interface-dots]");

    if (!track || !viewport || !previousButton ||
        !nextButton || !dotsContainer) {
        console.error("Gallery controls or track are missing.");
        return;
    }

    const slides = Array.from(
        track.querySelectorAll(".interface-slide")
    );

    if (slides.length === 0) {
        console.error("No gallery slides found.");
        return;
    }

    let currentIndex = 0;
    let startX = 0;

    // Create navigation dots automatically.
    dotsContainer.innerHTML = "";

    const dots = slides.map(function (slide, index) {

        const dot = document.createElement("button");

        dot.type = "button";
        dot.setAttribute("aria-label", `Show screenshot ${index + 1}`);

        dotsContainer.appendChild(dot);

        dot.addEventListener("click", function () {
            showSlide(index);
        });

        return dot;
    });

    // Display the selected screenshot.
    function showSlide(index) {

        currentIndex = (index + slides.length) % slides.length;

        track.style.transform =
            `translateX(-${currentIndex * 100}%)`;

        dots.forEach(function (dot, dotIndex) {

            if (dotIndex === currentIndex) {
                dot.setAttribute("aria-current", "true");
            } else {
                dot.removeAttribute("aria-current");
            }

        });
    }

    // Previous screenshot.
    previousButton.addEventListener("click", function () {
        showSlide(currentIndex - 1);
    });

    // Next screenshot.
    nextButton.addEventListener("click", function () {
        showSlide(currentIndex + 1);
    });

    // Keyboard navigation.
    viewport.addEventListener("keydown", function (event) {

        if (event.key === "ArrowRight") {
            showSlide(currentIndex + 1);
        }

        if (event.key === "ArrowLeft") {
            showSlide(currentIndex - 1);
        }
    });

    // Touch and mouse swipe.
    viewport.addEventListener("pointerdown", function (event) {
        startX = event.clientX;
    });

    viewport.addEventListener("pointerup", function (event) {

        const distance = event.clientX - startX;

        if (Math.abs(distance) > 50) {
            showSlide(distance < 0 ? currentIndex + 1 : currentIndex - 1);
        }
    });

    showSlide(0);
});
