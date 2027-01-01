extends Control


const BUTTON_UP = preload("uid://vi3ocrt4lpvl")
const BUTTON_DOWN = preload("uid://bxtny6exuopx6")
@onready var label: Label = $Label
@export var button_text: String

@export var button_scene_redirect: PackedScene

@onready var button_sprite: Sprite2D = $ButtonSprite


func setup(_button_text: String) -> void: 
	button_text = _button_text

func _ready() -> void:
	label.text = button_text


func _on_button_button_down() -> void:
	button_sprite.texture = BUTTON_DOWN
	label.position.x -= 4
	label.position.y += 4



func _on_button_button_up() -> void:
	button_sprite.texture = BUTTON_UP
	label.position.x += 4
	label.position.y -= 4
	if self.button_scene_redirect != null:
		get_tree().change_scene_to_packed(button_scene_redirect)
	else:
		get_tree().call_deferred("reload_current_scene")
