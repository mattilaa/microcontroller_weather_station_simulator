*** Settings ***
Documentation       Simulated BLE discovery, sensor reads, and link recovery in QEMU.
Resource            resources/firmware.resource

Test Setup          Boot Firmware    speed=1
Test Teardown       Shut Down Firmware


*** Test Cases ***
Discovers Reads And Disconnects From The Weather Station
    BLE Command Should Reply    scan    ok ble scan weather-station
    ${session}=    Connect To Weather Station
    ${reading}=    Read BLE Weather    ${session}
    Dictionary Should Contain Key    ${reading}    temperature
    Dictionary Should Contain Key    ${reading}    humidity
    Dictionary Should Contain Key    ${reading}    pressure
    BLE Command Should Reply    disconnect ${session}    ok ble disconnected
    BLE Command Should Reply    read ${session}    error: BLE not connected

Refuses A Connection While The Peripheral Is Unavailable
    BLE Command Should Reply    fault unavailable    ok ble fault unavailable
    BLE Command Should Reply    scan    ok ble scan none
    BLE Command Should Reply    connect weather-station    error: BLE device unavailable
    BLE Command Should Reply    fault clear    ok ble fault clear
    ${session}=    Connect To Weather Station
    ${reading}=    Read BLE Weather    ${session}
    Dictionary Should Contain Key    ${reading}    temperature

Can Retry After Connect And Read Timeouts
    BLE Command Should Reply    fault timeout    ok ble fault timeout
    Run Keyword And Expect Error    No UDP reply to 'ble connect weather-station'*
    ...    Send UDP Command    ble connect weather-station    timeout=500ms
    ${session}=    Connect To Weather Station
    BLE Command Should Reply    fault timeout    ok ble fault timeout
    Run Keyword And Expect Error    No UDP reply to 'ble read ${session}'*
    ...    Send UDP Command    ble read ${session}    timeout=500ms
    ${reading}=    Read BLE Weather    ${session}
    Dictionary Should Contain Key    ${reading}    temperature

Drops An Active Link And Resumes Readings After Reconnect
    ${session}=    Connect To Weather Station
    ${before}=    Read BLE Weather    ${session}
    Dictionary Should Contain Key    ${before}    temperature
    BLE Command Should Reply    fault drop    ok ble fault drop
    BLE Command Should Reply    read ${session}    error: BLE link lost
    Send UDP Command    time 15:00
    ${new_session}=    Connect To Weather Station
    Should Not Be Equal    ${new_session}    ${session}
    BLE Command Should Reply    read ${session}    error: BLE not connected
    ${after}=    Read BLE Weather    ${new_session}
    Should Start With    ${after}[time]    15:00:

Idle Link Expires And Can Reconnect
    ${session}=    Connect To Weather Station
    Sleep    2.2s
    BLE Command Should Reply    read ${session}    error: BLE link lost
    ${new_session}=    Connect To Weather Station
    Should Not Be Equal    ${new_session}    ${session}


*** Keywords ***
BLE Command Should Reply
    [Arguments]    ${command}    ${expected}
    ${reply}=    Send UDP Command    ble ${command}
    Should Be Equal    ${reply}    ${expected}

Connect To Weather Station
    ${reply}=    Send UDP Command    ble connect weather-station
    Should Match Regexp    ${reply}    ^ok ble connected [1-9][0-9]*$
    ${session}=    Evaluate    $reply.split()[-1]
    RETURN    ${session}

Read BLE Weather
    [Arguments]    ${session}
    ${reply}=    Send UDP Command    ble read ${session}
    ${reading}=    Evaluate    json.loads($reply)    modules=json
    RETURN    ${reading}
