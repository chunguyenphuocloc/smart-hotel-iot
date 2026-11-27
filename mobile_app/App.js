import React, { useState, useEffect } from 'react';
import {
  StyleSheet,
  Text,
  View,
  TouchableOpacity,
  TextInput,
  ScrollView,
  SafeAreaView,
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Dimensions
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { MaterialCommunityIcons } from '@expo/vector-icons';
import { Audio } from 'expo-av';

// Buffer polyfill for MQTT.js inside React Native runtime
import { Buffer } from 'buffer';
global.Buffer = Buffer;

import mqtt from 'mqtt';

const { width } = Dimensions.get('window');

// =========================================================
// Shiftr MQTT Configuration
// =========================================================
const MQTT_BROKER_WS = process.env.EXPO_PUBLIC_MQTT_WS_URL || 'wss://your-broker.cloud.shiftr.io';
const MQTT_USERNAME = process.env.EXPO_PUBLIC_MQTT_USERNAME || 'YOUR_MQTT_USERNAME';
const MQTT_PASSWORD = process.env.EXPO_PUBLIC_MQTT_PASSWORD || 'YOUR_MQTT_PASSWORD';
const CLIENT_ID = 'expo_mobile_' + Math.random().toString(16).substring(2, 10);

export default function App() {
  const [client, setClient] = useState(null);
  const [connState, setConnState] = useState('Connecting'); // 'Connecting', 'Connected', 'Disconnected'
  
  // Room states
  const [selectedRoom, setSelectedRoom] = useState('101');
  const [roomData, setRoomData] = useState({
    '101': { temp: '--', humi: '--', light: '--', motion: 0, led1: 'OFF', led2: 'OFF' },
    '102': { temp: '--', humi: '--', light: '--', motion: 0, led1: 'OFF', led2: 'OFF' },
    '103': { temp: '--', humi: '--', light: '--', motion: 0, led1: 'OFF', led2: 'OFF' },
    '104': { temp: '--', humi: '--', light: '--', motion: 0, led1: 'OFF', led2: 'OFF' },
    '105': { temp: '--', humi: '--', light: '--', motion: 0, led1: 'OFF', led2: 'OFF' },
    '106': { temp: '--', humi: '--', light: '--', motion: 0, led1: 'OFF', led2: 'OFF' },
  });

  // Server IP state (editable in UI to call voice transcription endpoint)
  const [serverIp, setServerIp] = useState('192.168.1.15');

  // Voice recording states
  const [recording, setRecording] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [permissionResponse, requestPermission] = Audio.usePermissions();
  const [commandFeedback, setCommandFeedback] = useState('');

  useEffect(() => {
    console.log('Connecting to MQTT broker over WebSocket...');
    setConnState('Connecting');

    const mqttClient = mqtt.connect(MQTT_BROKER_WS, {
      clientId: CLIENT_ID,
      username: MQTT_USERNAME,
      password: MQTT_PASSWORD,
      clean: true,
      keepalive: 60,
    });

    mqttClient.on('connect', () => {
      console.log('MQTT client connected to Shiftr!');
      setConnState('Connected');

      // Subscribe to sensors of Room 101 and Room 102 using wildcards
      mqttClient.subscribe('hotel/floor1/+/sensors/+');
      // Subscribe to actuators status of Room 101 and Room 102 using wildcards
      mqttClient.subscribe('hotel/floor1/+/actuators/+/status');
    });

    mqttClient.on('message', (topic, payload) => {
      const msgStr = payload.toString();
      console.log(`MQTT Received: ${topic} -> ${msgStr}`);

      try {
        const data = JSON.parse(msgStr);
        const parts = topic.split('/');
        
        if (parts.length >= 5) {
          const room = parts[2].replace('room', ''); // e.g. "101" or "102"
          const category = parts[3]; // "sensors" or "actuators"
          const itemType = parts[4]; // e.g. "temperature" or "led1"
          
          setRoomData(prev => {
            const currentRoom = prev[room];
            if (!currentRoom) return prev;
            
            const updatedRoom = { ...currentRoom };
            if (category === 'sensors') {
              if (itemType === 'temperature') updatedRoom.temp = data.value;
              else if (itemType === 'humidity') updatedRoom.humi = data.value;
              else if (itemType === 'light') updatedRoom.light = data.value;
              else if (itemType === 'motion') updatedRoom.motion = data.value;
            } else if (category === 'actuators') {
              if (itemType === 'led1') updatedRoom.led1 = data.status || data;
              else if (itemType === 'led2') updatedRoom.led2 = data.status || data;
            }
            return { ...prev, [room]: updatedRoom };
          });
        }
      } catch (err) {
        // Fallback for raw text payloads
        const cleanMsg = msgStr.trim().toUpperCase();
        const parts = topic.split('/');
        if (parts.length >= 5) {
          const room = parts[2].replace('room', '');
          const category = parts[3];
          const itemType = parts[4];
          if (category === 'actuators' && (cleanMsg === 'ON' || cleanMsg === 'OFF')) {
            setRoomData(prev => {
              const currentRoom = prev[room];
              if (!currentRoom) return prev;
              const updatedRoom = { ...currentRoom };
              if (itemType === 'led1') updatedRoom.led1 = cleanMsg;
              else if (itemType === 'led2') updatedRoom.led2 = cleanMsg;
              return { ...prev, [room]: updatedRoom };
            });
          } else {
            console.warn('Failed to parse JSON payload:', err);
          }
        }
      }
    });

    mqttClient.on('close', () => {
      console.log('MQTT connection closed.');
      setConnState('Disconnected');
    });

    mqttClient.on('error', (err) => {
      console.error('MQTT error:', err);
      setConnState('Disconnected');
    });

    setClient(mqttClient);

    return () => {
      if (mqttClient) {
        mqttClient.end();
      }
    };
  }, []);

  // Send actuator commands via MQTT
  const toggleActuator = (actuatorName, currentStatus) => {
    if (!client || connState !== 'Connected') return;

    const nextStatus = currentStatus === 'ON' ? 'OFF' : 'ON';
    const topic = `hotel/floor1/room${selectedRoom}/actuators/${actuatorName}/cmd`;

    const payload = JSON.stringify({ command: nextStatus });
    client.publish(topic, payload);
    console.log(`MQTT Publish command: ${topic} -> ${payload}`);
  };

  // Voice recording handlers
  async function startRecording() {
    try {
      if (recording || isRecording) {
        console.log('Recording already in progress or preparing, skipping start.');
        return;
      }

      if (permissionResponse.status !== 'granted') {
        console.log('Requesting microphone permission...');
        await requestPermission();
        return;
      }

      await Audio.setAudioModeAsync({
        allowsRecordingIOS: true,
        playsInSilentModeIOS: true,
      });

      const WAV_RECORDING_OPTIONS = {
        android: {
          extension: '.wav',
          outputFormat: Audio.AndroidOutputFormat.DEFAULT,
          audioEncoder: Audio.AndroidAudioEncoder.DEFAULT,
          sampleRate: 16000,
          numberOfChannels: 1,
          bitRate: 128000,
        },
        ios: {
          extension: '.wav',
          outputFormat: Audio.IOSOutputFormat.LINEARPCM,
          audioQuality: Audio.IOSAudioQuality.HIGH,
          sampleRate: 16000,
          numberOfChannels: 1,
          bitRate: 128000,
          linearPCMBitDepth: 16,
          linearPCMIsBigEndian: false,
          linearPCMIsFloat: false,
        },
      };

      console.log('Starting recording...');
      const { recording } = await Audio.Recording.createAsync(
        WAV_RECORDING_OPTIONS
      );
      setRecording(recording);
      setIsRecording(true);
      setCommandFeedback('Đang nghe... Hãy nói lệnh của bạn');
    } catch (err) {
      console.error('Failed to start recording', err);
      setCommandFeedback('Lỗi: Không khởi động được Micro');
    }
  }

  async function stopRecording() {
    if (!recording) return;

    console.log('Stopping recording...');
    setIsRecording(false);
    setRecording(null);
    
    try {
      await recording.stopAndUnloadAsync();
      await Audio.setAudioModeAsync({
        allowsRecordingIOS: false,
      });
      
      const uri = recording.getURI();
      console.log('Recording saved at:', uri);
      
      // Upload audio to Flask voice-control API
      uploadAudioFile(uri);
    } catch (err) {
      console.error('Failed to stop recording', err);
      setCommandFeedback('Lỗi: Không lưu được âm thanh');
    }
  }

  const uploadAudioFile = async (fileUri) => {
    setCommandFeedback('Đang phân tích giọng nói...');
    
    try {
      const formData = new FormData();
      formData.append('audio', {
        uri: fileUri,
        name: 'voice.wav',
        type: 'audio/wav',
      });

      let baseIp = serverIp.trim();
      let uploadUrl = baseIp;
      if (!uploadUrl.startsWith('http://') && !uploadUrl.startsWith('https://')) {
        uploadUrl = `http://${uploadUrl}`;
        if (uploadUrl.indexOf(':', 7) === -1) {
          uploadUrl = `${uploadUrl}:5000`;
        }
      }
      uploadUrl = `${uploadUrl}/api/voice-control?api_key=YOUR_MOBILE_API_KEY&room=${selectedRoom}`;
      console.log('Uploading to:', uploadUrl);

      const response = await fetch(uploadUrl, {
        method: 'POST',
        body: formData,
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      const responseText = await response.text();
      let result;
      try {
        result = JSON.parse(responseText);
      } catch (parseErr) {
        console.error('Failed to parse response as JSON. Response text was:', responseText);
        setCommandFeedback(`Lỗi: Server trả về dữ liệu không hợp lệ (HTTP ${response.status}). Có thể bạn đã điền sai link Server hoặc Tunnel bị gián đoạn.`);
        return;
      }

      if (result.success) {
        setCommandFeedback(`Lệnh: "${result.data.text}"\nRobot: ${result.data.feedback}`);
      } else {
        setCommandFeedback(`Lỗi: ${result.message}`);
      }
    } catch (err) {
      console.error('Voice upload error:', err);
      setCommandFeedback('Lỗi: Không kết nối được tới Flask backend. Vui lòng kiểm tra lại IP hoặc Tunnel!');
    }

    setTimeout(() => {
      setCommandFeedback('');
    }, 6000);
  };

  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar style="dark" />
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={{ flex: 1 }}
      >
        <ScrollView contentContainerStyle={styles.container}>
          {/* Header */}
          <View style={styles.header}>
            <View>
              <Text style={styles.headerTitle}>Lộc Hotel Smart Room</Text>
              <Text style={styles.headerSubtitle}>Mạch Thử Nghiệm IoT</Text>
            </View>
            <View style={styles.connStatusContainer}>
              <View style={[
                styles.statusDot, 
                connState === 'Connected' ? styles.dotGreen : connState === 'Connecting' ? styles.dotYellow : styles.dotRed
              ]} />
              <Text style={styles.connStatusText}>
                {connState === 'Connected' ? 'Cloud Connected' : connState === 'Connecting' ? 'Connecting...' : 'Disconnected'}
              </Text>
            </View>
          </View>

          {/* Room Selector Tab Bar */}
          <View style={styles.roomSelectorContainer}>
            {['101', '102', '103', '104', '105', '106'].map((room) => (
              <TouchableOpacity
                key={room}
                style={[styles.roomTab, selectedRoom === room && styles.roomTabActive]}
                onPress={() => setSelectedRoom(room)}
              >
                <Text style={[styles.roomTabText, selectedRoom === room && styles.roomTabTextActive]}>
                  P. {room}
                </Text>
              </TouchableOpacity>
            ))}
          </View>

          {/* Sensor Grid */}
          <Text style={styles.sectionTitle}>Chỉ Số Cảm Biến</Text>
          <View style={styles.grid}>
            
            {/* Temp Card */}
            <View style={styles.card}>
              <MaterialCommunityIcons name="thermometer" size={32} color="#f43f5e" />
              <Text style={styles.cardVal}>{roomData[selectedRoom].temp}°C</Text>
              <Text style={styles.cardLabel}>Nhiệt Độ</Text>
            </View>

            {/* Humi Card */}
            <View style={styles.card}>
              <MaterialCommunityIcons name="water-percent" size={32} color="#0ea5e9" />
              <Text style={styles.cardVal}>{roomData[selectedRoom].humi}%</Text>
              <Text style={styles.cardLabel}>Độ Ẩm</Text>
            </View>

            {/* Light Card */}
            <View style={styles.card}>
              <MaterialCommunityIcons name="weather-sunny" size={32} color="#eab308" />
              <Text style={styles.cardVal}>{roomData[selectedRoom].light} lx</Text>
              <Text style={styles.cardLabel}>Ánh Sáng</Text>
            </View>

            {/* Motion Card */}
            <View style={[styles.card, roomData[selectedRoom].motion === 1 && styles.cardActiveMotion]}>
              <MaterialCommunityIcons 
                name="run" 
                size={32} 
                color={roomData[selectedRoom].motion === 1 ? '#ffffff' : '#22c55e'} 
              />
              <Text style={[styles.cardVal, roomData[selectedRoom].motion === 1 && styles.cardTextActive]}>
                {roomData[selectedRoom].motion === 1 ? 'Chuyển Động' : 'Yên Tĩnh'}
              </Text>
              <Text style={[styles.cardLabel, roomData[selectedRoom].motion === 1 && styles.cardTextActiveSub]}>PIR Sensor</Text>
            </View>

          </View>

          {/* Controls */}
          <Text style={styles.sectionTitle}>Điều Khiển Thiết Bị</Text>
          <View style={styles.controlsContainer}>
            
            {/* LED 1 Card */}
            <TouchableOpacity 
              activeOpacity={0.8}
              onPress={() => toggleActuator('led1', roomData[selectedRoom].led1)}
              style={[styles.controlRow, roomData[selectedRoom].led1 === 'ON' && styles.controlRowActive]}
            >
              <View style={styles.controlInfo}>
                <View style={[styles.iconContainer, roomData[selectedRoom].led1 === 'ON' && styles.iconActive]}>
                  <MaterialCommunityIcons 
                    name={roomData[selectedRoom].led1 === 'ON' ? "lightbulb" : "lightbulb-outline"} 
                    size={28} 
                    color={roomData[selectedRoom].led1 === 'ON' ? "#eab308" : "#94a3b8"} 
                  />
                </View>
                <View style={{ marginLeft: 12 }}>
                  <Text style={[styles.controlTitle, roomData[selectedRoom].led1 === 'ON' && styles.textActive]}>Đèn Số 1</Text>
                  <Text style={styles.controlSubtitle}>Relay Pin D0 (Đèn Trần)</Text>
                </View>
              </View>
              <View style={[styles.statusBadge, roomData[selectedRoom].led1 === 'ON' ? styles.badgeOn : styles.badgeOff]}>
                <Text style={[styles.badgeText, roomData[selectedRoom].led1 === 'ON' ? styles.badgeTextOn : styles.badgeTextOff]}>
                  {roomData[selectedRoom].led1}
                </Text>
              </View>
            </TouchableOpacity>

            {/* LED 2 Card */}
            <TouchableOpacity 
              activeOpacity={0.8}
              onPress={() => toggleActuator('led2', roomData[selectedRoom].led2)}
              style={[styles.controlRow, roomData[selectedRoom].led2 === 'ON' && styles.controlRowActive]}
            >
              <View style={styles.controlInfo}>
                <View style={[styles.iconContainer, roomData[selectedRoom].led2 === 'ON' && styles.iconActive]}>
                  <MaterialCommunityIcons 
                    name={roomData[selectedRoom].led2 === 'ON' ? "lightbulb" : "lightbulb-outline"} 
                    size={28} 
                    color={roomData[selectedRoom].led2 === 'ON' ? "#eab308" : "#94a3b8"} 
                  />
                </View>
                <View style={{ marginLeft: 12 }}>
                  <Text style={[styles.controlTitle, roomData[selectedRoom].led2 === 'ON' && styles.textActive]}>Đèn Số 2</Text>
                  <Text style={styles.controlSubtitle}>Relay Pin D3 (Đèn Bàn)</Text>
                </View>
              </View>
              <View style={[styles.statusBadge, roomData[selectedRoom].led2 === 'ON' ? styles.badgeOn : styles.badgeOff]}>
                <Text style={[styles.badgeText, roomData[selectedRoom].led2 === 'ON' ? styles.badgeTextOn : styles.badgeTextOff]}>
                  {roomData[selectedRoom].led2}
                </Text>
              </View>
            </TouchableOpacity>

          </View>

          {/* Voice Input Panel */}
          <Text style={styles.sectionTitle}>Trợ Lý Giọng Nói Trực Tiếp</Text>
          <View style={styles.voicePanel}>
            <Text style={styles.voiceIntro}>
              Nhấn giữ nút Micro bên dưới, nói câu lệnh điều khiển (ví dụ: "bật đèn 1", "tắt đèn 2") rồi thả tay ra:
            </Text>
            
            <View style={styles.voiceActionContainer}>
              <TouchableOpacity
                onPressIn={startRecording}
                onPressOut={stopRecording}
                activeOpacity={0.7}
                style={[styles.micButton, isRecording && styles.micButtonActive]}
              >
                <MaterialCommunityIcons 
                  name={isRecording ? "microphone" : "microphone-outline"} 
                  size={36} 
                  color="#ffffff" 
                />
              </TouchableOpacity>
              <Text style={styles.micButtonText}>
                {isRecording ? 'THẢ RA ĐỂ GỬI LỆNH' : 'NHẤN GIỮ ĐỂ NÓI'}
              </Text>
            </View>

            {commandFeedback ? (
              <View style={styles.feedbackContainer}>
                <MaterialCommunityIcons name="robot" size={20} color="#b89742" />
                <Text style={styles.feedbackText}>{commandFeedback}</Text>
              </View>
            ) : null}
          </View>

          {/* Settings Section for Server IP */}
          <Text style={styles.sectionTitle}>Cấu Hình Địa Chỉ Server</Text>
          <View style={styles.settingsPanel}>
            <Text style={styles.settingsLabel}>IP Máy Tính Chạy Backend (Cổng 5000):</Text>
            <TextInput
              value={serverIp}
              onChangeText={setServerIp}
              placeholder="Nhập IP LAN máy tính (vd: 192.168.1.15)"
              placeholderTextColor="#64748b"
              style={styles.settingsInput}
            />
            <Text style={styles.settingsTip}>
              * Dùng để chuyển tệp giọng nói của bạn đến AI dịch trên máy tính.
            </Text>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#fcfbfa', // Bright warm white/pearl
  },
  container: {
    padding: 20,
    paddingTop: Platform.OS === 'android' ? 40 : 15,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 25,
    borderBottomWidth: 1,
    borderBottomColor: '#f3e8d0', // Delicate gold separator
    paddingBottom: 15,
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#1e293b', // Deep slate for contrast
    letterSpacing: -0.5,
  },
  headerSubtitle: {
    fontSize: 13,
    color: '#b89742', // Warm gold
    marginTop: 2,
    fontWeight: '700',
    textTransform: 'uppercase',
    letterSpacing: 0.5,
  },
  roomSelectorContainer: {
    flexDirection: 'row',
    backgroundColor: '#f1ebd9', // Warm light cream
    borderRadius: 24,
    padding: 4,
    marginBottom: 22,
    borderWidth: 1,
    borderColor: '#e5dbbe',
  },
  roomTab: {
    flex: 1,
    paddingVertical: 10,
    alignItems: 'center',
    borderRadius: 20,
  },
  roomTabActive: {
    backgroundColor: '#b89742', // Royal gold active state
    shadowColor: '#b89742',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 4,
  },
  roomTabText: {
    fontSize: 13,
    fontWeight: 'bold',
    color: '#7c725e', // Slate brown
  },
  roomTabTextActive: {
    color: '#ffffff', // White text on active tab
  },
  connStatusContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#ffffff',
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 20,
    borderWidth: 1,
    borderColor: '#f5e3b5',
    shadowColor: '#b89742',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.05,
    shadowRadius: 4,
    elevation: 1,
  },
  statusDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    marginRight: 6,
  },
  dotGreen: {
    backgroundColor: '#10b981',
    shadowColor: '#10b981',
    shadowOffset: { width: 0, height: 0 },
    shadowOpacity: 0.8,
    shadowRadius: 4,
  },
  dotYellow: {
    backgroundColor: '#f59e0b',
  },
  dotRed: {
    backgroundColor: '#ef4444',
  },
  connStatusText: {
    fontSize: 11,
    color: '#7c725e',
    fontWeight: '700',
  },
  sectionTitle: {
    fontSize: 12,
    fontWeight: 'bold',
    color: '#b89742', // Warm gold
    marginTop: 18,
    marginBottom: 12,
    textTransform: 'uppercase',
    letterSpacing: 1.5,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    marginBottom: 15,
  },
  card: {
    width: (width - 50) / 2,
    backgroundColor: '#ffffff', // Clean white
    borderRadius: 24,
    padding: 18,
    marginBottom: 12,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#f5e3b5', // Light gold border
    shadowColor: '#b89742',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.08,
    shadowRadius: 6,
    elevation: 2,
  },
  cardActiveMotion: {
    backgroundColor: '#fff1f2', // Delicate red glow for motion detection
    borderColor: '#fca5a5',
  },
  cardVal: {
    fontSize: 22,
    fontWeight: 'bold',
    color: '#1e293b', // Deep Slate
    marginTop: 12,
    textAlign: 'center',
  },
  cardLabel: {
    fontSize: 11,
    color: '#64748b',
    marginTop: 4,
    fontWeight: '600',
  },
  cardTextActive: {
    color: '#e11d48', // Red motion text
  },
  cardTextActiveSub: {
    color: '#f43f5e',
  },
  controlsContainer: {
    marginBottom: 15,
  },
  controlRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: '#ffffff',
    borderRadius: 20,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#f5e3b5',
    shadowColor: '#b89742',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.06,
    shadowRadius: 6,
    elevation: 2,
  },
  controlRowActive: {
    borderColor: '#b89742',
    backgroundColor: '#fcfbfa',
  },
  controlInfo: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  iconContainer: {
    width: 48,
    height: 48,
    borderRadius: 14,
    backgroundColor: '#f8fafc',
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#f1f5f9',
  },
  iconActive: {
    backgroundColor: '#fffbeb', // soft yellow/gold highlight
    borderColor: '#fde68a',
  },
  controlTitle: {
    fontSize: 15,
    fontWeight: 'bold',
    color: '#1e293b',
  },
  textActive: {
    color: '#b89742', // Active gold text
  },
  controlSubtitle: {
    fontSize: 11,
    color: '#64748b',
    marginTop: 2,
  },
  statusBadge: {
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 12,
    minWidth: 54,
    alignItems: 'center',
  },
  badgeOn: {
    backgroundColor: '#b89742', // active gold
  },
  badgeOff: {
    backgroundColor: '#f1f5f9',
  },
  badgeText: {
    fontWeight: 'bold',
    fontSize: 11,
    letterSpacing: 0.5,
  },
  badgeTextOn: {
    color: '#ffffff',
  },
  badgeTextOff: {
    color: '#64748b',
  },
  voicePanel: {
    backgroundColor: '#ffffff',
    borderRadius: 24,
    padding: 18,
    borderWidth: 1,
    borderColor: '#f5e3b5',
    shadowColor: '#b89742',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.06,
    shadowRadius: 6,
    elevation: 2,
    marginBottom: 15,
  },
  voiceIntro: {
    fontSize: 12,
    color: '#64748b',
    lineHeight: 18,
    marginBottom: 16,
  },
  voiceActionContainer: {
    alignItems: 'center',
    justifyContent: 'center',
    marginVertical: 12,
  },
  micButton: {
    backgroundColor: '#b89742', // Gold mic button
    width: 76,
    height: 76,
    borderRadius: 38,
    justifyContent: 'center',
    alignItems: 'center',
    shadowColor: '#b89742',
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.35,
    shadowRadius: 12,
    elevation: 8,
  },
  micButtonActive: {
    backgroundColor: '#ef4444',
    shadowColor: '#ef4444',
    transform: [{ scale: 1.08 }],
  },
  micButtonText: {
    color: '#7c725e', // slate brown
    fontSize: 12,
    fontWeight: 'bold',
    marginTop: 14,
    letterSpacing: 0.8,
  },
  feedbackContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 16,
    backgroundColor: '#fffbeb', // soft warm ivory
    padding: 14,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: '#fde68a',
  },
  feedbackText: {
    color: '#b45309',
    fontSize: 13,
    marginLeft: 8,
    fontWeight: '600',
    lineHeight: 18,
    flex: 1,
  },
  settingsPanel: {
    backgroundColor: '#ffffff',
    borderRadius: 24,
    padding: 18,
    borderWidth: 1,
    borderColor: '#f5e3b5',
    shadowColor: '#b89742',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.06,
    shadowRadius: 6,
    elevation: 2,
    marginBottom: 35,
  },
  settingsLabel: {
    fontSize: 12,
    color: '#7c725e',
    fontWeight: 'bold',
    marginBottom: 8,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
  },
  settingsInput: {
    backgroundColor: '#fcfbfa',
    color: '#1e293b',
    borderRadius: 14,
    height: 48,
    paddingHorizontal: 14,
    fontSize: 14,
    borderWidth: 1,
    borderColor: '#f5e3b5',
  },
  settingsTip: {
    fontSize: 11,
    color: '#94a3b8',
    marginTop: 8,
    fontStyle: 'italic',
  }
});
