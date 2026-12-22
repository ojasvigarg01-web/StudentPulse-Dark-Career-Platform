
document.querySelectorAll("[data-prompt]").forEach(function(button){
  button.addEventListener("click", function(){
    const field=document.getElementById("tutorPrompt");
    if(field){field.value=button.getAttribute("data-prompt");field.focus();}
  });
});
