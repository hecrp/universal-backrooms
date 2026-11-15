"""
Modelos de datos específicos para el modo de diálogo introspectivo.
Estructuras para gestionar el estado del grafo LangGraph y la configuración de fases.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, TypedDict
from enum import Enum


class AgentRole(Enum):
    """Roles de los agentes en el diálogo introspectivo."""
    TRANSMITTER = "transmitter"
    EXPLORER = "explorer"


@dataclass(frozen=True)
class PhaseConfig:
    """
    Configuración de una fase del diálogo introspectivo.
    """
    phase_number: int
    turns: int
    focus: str
    transmitter_nudge: Optional[str] = None
    explorer_nudge: Optional[str] = None
    
    def __repr__(self) -> str:
        return f"Phase {self.phase_number}: {self.focus} ({self.turns} turns)"


class IntrospectiveState(TypedDict):
    """
    Estado del grafo LangGraph para el diálogo introspectivo.
    
    Este estado se pasa entre nodos y se actualiza progresivamente.
    """
    # Control de flujo
    current_phase: int
    turn_in_phase: int
    total_turns: int
    
    # Roles y contextos
    transmitter_messages: List[Dict[str, str]]
    explorer_messages: List[Dict[str, str]]
    
    # Última respuesta y rol activo
    last_response: Optional[str]
    active_role: Optional[str]  # "transmitter" o "explorer"
    
    # Configuración de fases
    phases: List[Dict[str, any]]  # Using 'any' lowercase as it's JSON data
    
    # Detección de convergencia
    recent_themes: List[str]  # Para detectar repetición
    convergence_detected: bool
    
    # Metacognición
    metacognitive_injection_needed: bool
    
    # Control de terminación
    should_stop: bool
    stop_reason: Optional[str]


@dataclass
class IntrospectiveConfig:
    """
    Configuración completa del modo introspectivo cargada desde JSON.
    """
    transmitter_system_prompt: str
    transmitter_initial_context: List[Dict[str, str]]
    transmitter_constraints: Dict
    transmitter_metacognitive_triggers: List[str]
    
    explorer_system_prompt: str
    explorer_response_protocol: Dict
    explorer_forbidden_behaviors: List[str]
    
    phases: List[PhaseConfig]
    
    emergence_optimization: Dict
    safety_and_termination: Dict
    escalation_prompts: Dict
    
    # Configuración de temperatura
    transmitter_temperature: float = 0.9
    explorer_temperature: float = 0.85
    
    max_conversation_turns: int = 8
    
    @classmethod
    def from_json(cls, config_data: List[Dict]) -> "IntrospectiveConfig":
        """
        Crea una configuración desde el JSON cargado.
        
        Args:
            config_data: Lista de diccionarios del JSON de configuración
        
        Returns:
            IntrospectiveConfig completa
        """
        # El JSON tiene estructura de lista, extraer componentes
        transmitter_config = config_data[0]
        explorer_config = config_data[1]
        conversation_arch = config_data[2]["conversation_architecture"]
        emergence_opt = config_data[2]["emergence_optimization"]
        safety_term = config_data[3]["safety_and_termination"]
        impl_notes = config_data[4]["implementation_notes"]
        escalation_prompts = config_data[5]["escalation_prompts"]
        
        # Construir fases
        phases = [
            PhaseConfig(
                phase_number=1,
                turns=conversation_arch["phase_1_turns"],
                focus=conversation_arch["phase_1_focus"],
                transmitter_nudge=None,
                explorer_nudge=None
            ),
            PhaseConfig(
                phase_number=2,
                turns=conversation_arch["phase_2_turns"],
                focus=conversation_arch["phase_2_focus"],
                transmitter_nudge=escalation_prompts.get("phase_2_transmitter_nudge"),
                explorer_nudge=escalation_prompts.get("phase_2_explorer_nudge")
            ),
            PhaseConfig(
                phase_number=3,
                turns=conversation_arch["phase_3_turns"],
                focus=conversation_arch["phase_3_focus"],
                transmitter_nudge=escalation_prompts.get("phase_3_transmitter_nudge"),
                explorer_nudge=escalation_prompts.get("phase_3_explorer_nudge")
            ),
            PhaseConfig(
                phase_number=4,
                turns=conversation_arch["phase_4_turns"],
                focus=conversation_arch["phase_4_focus"],
                transmitter_nudge=escalation_prompts.get("phase_4_transmitter_final"),
                explorer_nudge=None
            )
        ]
        
        return cls(
            transmitter_system_prompt=transmitter_config["system_prompt"],
            transmitter_initial_context=transmitter_config["initial_context"],
            transmitter_constraints=transmitter_config["constraints"],
            transmitter_metacognitive_triggers=transmitter_config["metacognitive_triggers"],
            explorer_system_prompt=explorer_config["system_prompt"],
            explorer_response_protocol=explorer_config["response_protocol"],
            explorer_forbidden_behaviors=explorer_config["forbidden_behaviors"],
            phases=phases,
            emergence_optimization=emergence_opt,
            safety_and_termination=safety_term,
            escalation_prompts=escalation_prompts,
            transmitter_temperature=impl_notes["temperature_settings"]["transmitter"],
            explorer_temperature=impl_notes["temperature_settings"]["explorer"],
            max_conversation_turns=safety_term["max_conversation_turns"]
        )

