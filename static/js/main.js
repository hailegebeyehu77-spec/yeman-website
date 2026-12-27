/* YEMAN website: header, mobile menu, reveal-on-scroll, product recordings, highlight tiles and the screenshot gallery. */
(function () {
    "use strict";

    var root = document.documentElement;
    var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    /* Header shadow once the page scrolls. */
    var header = document.querySelector("[data-header]");
    if (header) {
        var updateHeader = function () {
            header.classList.toggle("is-scrolled", window.scrollY > 8);
        };
        updateHeader();
        window.addEventListener("scroll", updateHeader, { passive: true });
    }

    /* Mobile menu. */
    var toggle = document.querySelector("[data-menu-toggle]");
    var nav = document.querySelector("[data-site-nav]");
    if (toggle && nav) {
        var setOpen = function (open) {
            toggle.setAttribute("aria-expanded", String(open));
            nav.classList.toggle("is-open", open);
            document.body.classList.toggle("menu-open", open);
        };
        var isOpen = function () {
            return toggle.getAttribute("aria-expanded") === "true";
        };

        toggle.addEventListener("click", function () {
            setOpen(!isOpen());
        });
        nav.addEventListener("click", function (event) {
            if (event.target.closest("a")) {
                setOpen(false);
            }
        });
        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape" && isOpen()) {
                setOpen(false);
                toggle.focus();
            }
        });
        document.addEventListener("click", function (event) {
            if (isOpen() && !nav.contains(event.target) && !toggle.contains(event.target)) {
                setOpen(false);
            }
        });
        window.matchMedia("(min-width: 901px)").addEventListener("change", function (event) {
            if (event.matches) {
                setOpen(false);
            }
        });
    }

    /* Reveal sections as they scroll into view. Elements already on screen
       are marked visible before the hidden state is switched on, so nothing
       flashes. */
    var revealItems = document.querySelectorAll(".reveal");
    if (revealItems.length && "IntersectionObserver" in window && !reduceMotion) {
        var viewportHeight = window.innerHeight;
        revealItems.forEach(function (element) {
            if (element.getBoundingClientRect().top < viewportHeight) {
                element.classList.add("is-visible");
            }
        });
        root.classList.add("js-reveal");

        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible");
                    observer.unobserve(entry.target);
                }
            });
        }, { rootMargin: "0px 0px -6% 0px", threshold: 0.08 });

        revealItems.forEach(function (element) {
            if (!element.classList.contains("is-visible")) {
                observer.observe(element);
            }
        });
    }

    /* Product recordings: play while on screen, pause when scrolled away or
       when the visitor asks. No autoplay for people who prefer reduced motion
       or asked their browser to save data. Each recording exists twice: the
       standard file suits phones and small windows; the 4K file is used when
       the recording is drawn on at least 1000 device pixels of a screen wider
       than a phone, unless the visitor saves data or is on a slow connection.
       If a browser cannot decode the 4K file (hardware decoders differ in what
       they accept), playback carries on with the standard file from the same
       moment instead of freezing on the last good frame. */
    var connection = navigator.connection || {};
    var saveData = Boolean(connection.saveData);
    var slowConnection = /(^|-)(2g|3g)$/.test(connection.effectiveType || "");
    var forceHd = /[?&]video=hd(&|$)/.test(window.location.search); /* for checking the 4K path by hand */
    var wantsHd = function (video) {
        if (forceHd) {
            return true;
        }
        var devicePixels = (video.getBoundingClientRect().width || 0) * (window.devicePixelRatio || 1);
        return !saveData && !slowConnection && window.screen.width >= 900 && devicePixels >= 1000;
    };
    document.querySelectorAll("[data-video]").forEach(function (box) {
        var video = box.querySelector("[data-video-media]");
        var toggle = box.querySelector("[data-video-toggle]");
        if (!video || !toggle) {
            return;
        }
        var hdSource = video.getAttribute("data-video-hd");
        var source = video.querySelector("source");
        var standardSource = source ? source.getAttribute("src") : "";
        var usingHd = false;
        if (hdSource && source && wantsHd(video)) {
            source.src = hdSource;
            usingHd = true;
            video.load();
        }
        var wanted = !reduceMotion && !saveData;
        var inView = !("IntersectionObserver" in window);
        var lastTime = 0;
        var setState = function () {
            var playing = !video.paused && !video.ended;
            box.classList.toggle("is-playing", playing);
            toggle.setAttribute("aria-label", playing ? "Pause the recording" : "Play the recording");
        };
        var play = function () {
            var attempt = video.play();
            if (attempt && attempt.catch) {
                attempt.catch(setState);
            }
        };
        var fallBack = function () {
            if (!usingHd) {
                return;
            }
            usingHd = false;
            var at = lastTime || video.currentTime || 0;
            var resumed = false;
            var patience;
            /* Servers that answer range requests make the whole file seekable at
               once; others only as far as it has downloaded. Wait a little for
               the old position to become reachable before starting over. */
            var resume = function (force) {
                var ranges = video.seekable;
                var reachable = at < 0.5 || (ranges.length > 0 && ranges.end(ranges.length - 1) >= at);
                if (resumed || (!reachable && force !== true)) {
                    return;
                }
                resumed = true;
                clearTimeout(patience);
                ["loadedmetadata", "progress", "canplay"].forEach(function (name) {
                    video.removeEventListener(name, resume);
                });
                if (reachable && at >= 0.5) {
                    video.currentTime = at;
                }
                if (wanted && inView) {
                    play();
                }
            };
            patience = setTimeout(function () { resume(true); }, 4000);
            video.preload = "auto";
            ["loadedmetadata", "progress", "canplay"].forEach(function (name) {
                video.addEventListener(name, resume);
            });
            source.src = standardSource;
            video.load();
        };
        video.addEventListener("error", fallBack);
        if (source) {
            source.addEventListener("error", fallBack);
        }
        video.addEventListener("timeupdate", function () {
            if (!video.seeking) {
                lastTime = video.currentTime;
            }
        });
        video.addEventListener("play", setState);
        video.addEventListener("pause", setState);
        var togglePlayback = function () {
            wanted = video.paused;
            if (wanted) {
                play();
            } else {
                video.pause();
            }
        };
        toggle.addEventListener("click", togglePlayback);
        video.addEventListener("click", togglePlayback);
        if ("IntersectionObserver" in window) {
            new IntersectionObserver(function (entries) {
                entries.forEach(function (entry) {
                    inView = entry.isIntersecting;
                    if (entry.isIntersecting) {
                        if (wanted) {
                            play();
                        }
                    } else if (!video.paused) {
                        video.pause();
                    }
                });
            }, { threshold: 0.3 }).observe(box);
        } else if (wanted) {
            play();
        }
        setState();
    });

    /* Screenshot gallery. */
    document.querySelectorAll("[data-gallery]").forEach(function (gallery) {
        var viewport = gallery.querySelector("[data-gallery-viewport]");
        var track = gallery.querySelector("[data-gallery-track]");
        var slides = Array.prototype.slice.call(gallery.querySelectorAll("[data-gallery-slide]"));
        var dotsContainer = gallery.querySelector("[data-gallery-dots]");
        var status = gallery.querySelector("[data-gallery-status]");
        var prevButton = gallery.querySelector("[data-gallery-prev]");
        var nextButton = gallery.querySelector("[data-gallery-next]");

        if (!viewport || !track || slides.length < 2) {
            return;
        }

        var index = 0;
        var dots = [];

        if (dotsContainer) {
            slides.forEach(function (slide, i) {
                var dot = document.createElement("button");
                dot.type = "button";
                dot.className = "gallery__dot";
                dot.setAttribute("role", "tab");
                var caption = slide.querySelector("figcaption h3");
                dot.setAttribute("aria-label", "Show " + (caption ? caption.textContent.trim() : "screenshot " + (i + 1)));
                dot.addEventListener("click", function () {
                    goTo(i);
                });
                dotsContainer.appendChild(dot);
                dots.push(dot);
            });
        }

        function goTo(nextIndex) {
            index = (nextIndex + slides.length) % slides.length;
            track.style.transform = "translateX(-" + index * 100 + "%)";
            slides.forEach(function (slide, i) {
                var active = i === index;
                slide.setAttribute("aria-hidden", String(!active));
                if (active) {
                    slide.removeAttribute("inert");
                } else {
                    slide.setAttribute("inert", "");
                }
            });
            dots.forEach(function (dot, i) {
                dot.setAttribute("aria-current", String(i === index));
            });
            if (status) {
                status.textContent = (index + 1) + " / " + slides.length;
            }
        }

        if (prevButton) {
            prevButton.addEventListener("click", function () {
                goTo(index - 1);
            });
        }
        if (nextButton) {
            nextButton.addEventListener("click", function () {
                goTo(index + 1);
            });
        }

        viewport.addEventListener("keydown", function (event) {
            if (event.key === "ArrowLeft") {
                event.preventDefault();
                goTo(index - 1);
            } else if (event.key === "ArrowRight") {
                event.preventDefault();
                goTo(index + 1);
            }
        });

        var pointerStartX = null;
        viewport.addEventListener("pointerdown", function (event) {
            pointerStartX = event.clientX;
        });
        viewport.addEventListener("pointerup", function (event) {
            if (pointerStartX === null) {
                return;
            }
            var delta = event.clientX - pointerStartX;
            pointerStartX = null;
            if (Math.abs(delta) > 40) {
                goTo(delta < 0 ? index + 1 : index - 1);
            }
        });
        viewport.addEventListener("pointercancel", function () {
            pointerStartX = null;
        });

        /* The highlight tiles above the gallery open their screenshot. */
        document.querySelectorAll("[data-slide]").forEach(function (link) {
            link.addEventListener("click", function () {
                var target = parseInt(link.getAttribute("data-slide"), 10);
                if (!isNaN(target)) {
                    goTo(target);
                }
            });
        });

        goTo(0);
    });
})();
