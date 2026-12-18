const searchPanel = document.querySelector("#searchPanel");
const searchToggle = document.querySelector(".search-toggle");

searchPanel.addEventListener("shown.bs.collapse", () => {
    searchPanel.querySelector("input").focus();
});

searchPanel.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
        bootstrap.Collapse.getInstance(searchPanel).hide();
        searchToggle.focus();
    }
});

// Remember the pet in the URL so Back and category breadcrumbs restore the right tab.
const petTabs = document.querySelector(".pet-tabs");
if (petTabs) {
    function restorePet() {
        const selected = location.hash === "#cat" ? "cat" : "dog";
        bootstrap.Tab.getOrCreateInstance(document.getElementById("tab-" + selected)).show();
    }

    restorePet();
    window.addEventListener("hashchange", restorePet);
    petTabs.addEventListener("shown.bs.tab", (event) => {
        const pet = event.target.id.replace("tab-", "");
        history.replaceState(history.state, "", "#" + pet);
    });
}

// Ask before submitting forms that cannot be undone, such as deleting an address.
document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
        if (!confirm(form.dataset.confirm)) {
            event.preventDefault();
        }
    });
});
