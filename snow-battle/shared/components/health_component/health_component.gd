class_name HealthComponent
extends Node2D


var max_health: int
var current_health: int
@onready var health_display: ProgressBar = $HealthDisplay


func setup(_max_health: int) -> void:
	max_health = _max_health
	current_health = max_health
	health_display.max_value = max_health
	


func heal(amount: int) -> void:
	current_health = clampi(current_health+amount, 0, max_health)
	update_health_display()

func take_damage(amount: int) -> void:
	current_health = clampi(current_health - amount, 0, max_health)
	update_health_display()

func is_alive() -> bool:
	return current_health > 0
	
func update_health_display() -> void:
	health_display.value = current_health
