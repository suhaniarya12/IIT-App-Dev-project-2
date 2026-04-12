export function login(ctx) {

  if (!ctx.username || !ctx.password) {
    alert("All fields required");
    return;
  }

  fetch("http://127.0.0.1:5000/auth/login", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      username: ctx.username,
      password: ctx.password
    })
  })
  .then(res => res.json())
  .then(data => {

    if(data.access_token){

      localStorage.setItem("token", data.access_token);
      localStorage.setItem("role", data.role);
      ctx.page = data.role;

    } else {
      alert("Login failed");
    }

  });
}