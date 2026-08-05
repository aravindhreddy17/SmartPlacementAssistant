const card = document.querySelector(".card-box");

document.addEventListener("mousemove", (e) => {

    const x = window.innerWidth / 2;
    const y = window.innerHeight / 2;

    const rotateY = (e.clientX - x) / 35;
    const rotateX = -(e.clientY - y) / 35;

    card.style.transform =
        `perspective(1000px)
         rotateX(${rotateX}deg)
         rotateY(${rotateY}deg)`;

});

document.addEventListener("mouseleave", () => {

    card.style.transform =
        "perspective(1000px) rotateX(0deg) rotateY(0deg)";

});