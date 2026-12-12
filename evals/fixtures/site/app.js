function editItem() { document.getElementById("content").textContent = "Editing"; }
function shareItem() { document.getElementById("content").textContent = "Shared"; }

document.getElementById("newsletter").addEventListener("submit", function (event) {
  event.preventDefault();
  var email = document.getElementById("news-email").value;
  if (email.indexOf("@") === -1) {
    return;
  }
  document.getElementById("content").textContent = "Subscribed";
});
